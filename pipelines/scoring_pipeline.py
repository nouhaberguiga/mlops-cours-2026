"""Pipeline Kubeflow complet pour le scoring crédit."""

from pathlib import Path

import kfp.kubernetes as kubernetes
import yaml
from kfp import compiler, dsl
from kfp.dsl import (
    HTML,
    Artifact,
    Dataset,
    Input,
    Markdown,
    Metrics,
    Model,
    Output,
)

PIPELINE_IMAGE = "localhost:5001/scoring-pipeline:1.2.0"
MLFLOW_URI = "http://mlflow.mlflow:5000"  # service MLflow vu depuis le cluster
DRIFT = yaml.safe_load(Path("params.yaml").read_text(encoding="utf-8"))["drift"]


@dsl.component(base_image=PIPELINE_IMAGE)
def ingest_data(raw_data: Output[Dataset]):
    from pipelines.stage import run_stage

    run_stage(
        "src.download",
        outputs={"data/raw/dataset.csv": raw_data.path},
    )


@dsl.component(base_image=PIPELINE_IMAGE, install_kfp_package=False)
def validate_data(
    raw_data: Input[Dataset],
    report: Output[Artifact],
    html: Output[HTML],
    checks: Output[Metrics],
) -> None:
    """Gate : suite Great Expectations ; un échec arrête le run."""
    import json
    from pathlib import Path

    from pipelines.stage import run_stage
    from src.dataset_config import load_config
    from src.validate_data import REPORT_HTML, REPORT_JSON

    cfg = load_config()
    run_stage(
        "src.validate_data",
        inputs={cfg.raw_path: raw_data.path},
        outputs={str(REPORT_JSON): report.path, str(REPORT_HTML): html.path},
    )
    summary = json.loads(Path(report.path).read_text())
    for name in ("n_checks", "n_failed", "rows", "positive_rate"):
        checks.log_metric(name, summary[name])


@dsl.component(base_image=PIPELINE_IMAGE)
def prepare_features(
    raw_data: Input[Dataset],
    train_data: Output[Dataset],
    test_data: Output[Dataset],
    features_data: Output[Dataset],
):
    from pipelines.stage import run_stage

    run_stage(
        "src.prepare",
        inputs={"data/raw/dataset.csv": raw_data.path},
        outputs={
            "data/processed/train.csv": train_data.path,
            "data/processed/test.csv": test_data.path,
            "data/processed/features.parquet": features_data.path,
        },
    )


@dsl.component(base_image=PIPELINE_IMAGE, install_kfp_package=False)
def detect_drift(
    reference_data: Input[Dataset],
    current_data: Input[Dataset],
    report: Output[Artifact],
    table: Output[Markdown],
    html: Output[HTML],
    drift: Output[Metrics],
    ks_alpha: float,
    psi_threshold: float,
    drift_share: float,
    fail_on_drift: bool,
) -> bool:
    """Gate : python -m src.detect_drift ; renvoie True si les données courantes dérivent."""
    import json
    from pathlib import Path

    from pipelines.stage import run_stage
    from src.detect_drift import REPORT_HTML, REPORT_JSON, REPORT_MD

    reference, current = "data/drift/reference.csv", "data/drift/current.csv"
    run_stage(
        "src.detect_drift",
        args=[reference, current, "--ks-alpha", ks_alpha, "--psi-threshold", psi_threshold,
              "--drift-share", drift_share, *([] if fail_on_drift else ["--no-fail"])],
        inputs={reference: reference_data.path, current: current_data.path},
        outputs={str(REPORT_JSON): report.path, str(REPORT_MD): table.path,
                 str(REPORT_HTML): html.path},
    )  # fmt: skip
    summary = json.loads(Path(report.path).read_text())
    for name in ("n_columns", "n_drifted", "share_drifted"):
        drift.log_metric(name, summary[name])
    drift.log_metric("evidently_drifted_columns", summary["evidently"]["drifted_columns"])
    return bool(summary["drift_detected"])


@dsl.component(base_image=PIPELINE_IMAGE)
def train_model(
    raw_data: Input[Dataset],
    train_data: Input[Dataset],
    test_data: Input[Dataset],
    model: Output[Model],
    mlflow_uri: str,
    kfp_run_id: str,
):

    from mlflow import MlflowClient
    from mlflow.models import Model as MLflowModel

    from pipelines.stage import run_stage

    run_stage(
        "src.train",
        inputs={
            "data/raw/dataset.csv": raw_data.path,
            "data/processed/train.csv": train_data.path,
            "data/processed/test.csv": test_data.path,
        },
        outputs={"models/model": model.path},
        env={
            "MLFLOW_TRACKING_URI": mlflow_uri,
            "LAUNCHED_BY": "kfp",
        },
    )

    run_id = MLflowModel.load(model.path).metadata["mlflow_run_id"]
    client = MlflowClient(tracking_uri=mlflow_uri)
    client.set_tag(run_id, "launched_by", "kfp")
    client.set_tag(run_id, "kfp_run_id", kfp_run_id)

    model.metadata["mlflow_run_id"] = run_id
    print(f"Modèle entraîné. MLflow run_id : {run_id}")


@dsl.component(base_image=PIPELINE_IMAGE)
def evaluate_model(
    train_data: Input[Dataset],
    test_data: Input[Dataset],
    model: Input[Model],
    metrics_report: Output[Artifact],
    mlflow_uri: str,
):
    from pipelines.stage import run_stage

    run_stage(
        "src.evaluate",
        inputs={
            "data/processed/train.csv": train_data.path,
            "data/processed/test.csv": test_data.path,
            "models/model": model.path,
        },
        outputs={"reports/metrics.json": metrics_report.path},
        env={"MLFLOW_TRACKING_URI": mlflow_uri},
    )


@dsl.component(base_image=PIPELINE_IMAGE, install_kfp_package=False)
def validate_model(
    model: Input[Model],
    train_data: Input[Dataset],
    test_data: Input[Dataset],
    report: Output[Artifact],
    table: Output[Markdown],
    html: Output[HTML],
    checks: Output[Metrics],
) -> None:
    """Gate : python -m src.validate_model (Evidently + tests comportementaux pytest)."""
    import json
    from pathlib import Path

    from pipelines.stage import run_stage
    from src.dataset_config import load_config
    from src.train import MODEL_DIR, TEST_CSV, TRAIN_CSV
    from src.validate_model import REPORT_HTML, REPORT_JSON, REPORT_MD

    cfg = load_config()
    run_stage(
        "src.validate_model",
        inputs={str(MODEL_DIR): model.path, str(TRAIN_CSV): train_data.path,
                str(TEST_CSV): test_data.path},
        outputs={str(REPORT_JSON): report.path, str(REPORT_MD): table.path,
                 str(REPORT_HTML): html.path},
    )  # fmt: skip
    summary = json.loads(Path(report.path).read_text())
    for name in ("n_checks", "n_failed", cfg.primary_metric):
        checks.log_metric(name, summary[name])


@dsl.component(base_image=PIPELINE_IMAGE)
def register_model(
    model: Input[Model],
    registration_report: Output[Artifact],
    mlflow_uri: str,
):
    from pathlib import Path

    from mlflow.models import Model as MLflowModel

    from pipelines.stage import run_stage

    run_id = MLflowModel.load(model.path).metadata["mlflow_run_id"]

    run_stage(
        "src.promote",
        args=["--run-id", run_id],
        env={"MLFLOW_TRACKING_URI": mlflow_uri},
    )

    Path(registration_report.path).parent.mkdir(parents=True, exist_ok=True)
    Path(registration_report.path).write_text(
        f"Modèle scoring-model enregistré pour le run {run_id}\n",
        encoding="utf-8",
    )


@dsl.pipeline(
    name="scoring-pipeline",
    description=(
        "Pipeline de scoring crédit : ingestion, validation, préparation, "
        "entraînement, évaluation et registre."
    ),
)
def scoring_pipeline(
    mlflow_uri: str = MLFLOW_URI,
    ks_alpha: float = DRIFT["ks_alpha"],
    psi_threshold: float = DRIFT["psi_threshold"],
    drift_share: float = DRIFT["drift_share"],
):
    ingest = ingest_data()
    ingest.set_retry(2)
    ingest.set_memory_request("512Mi")
    ingest.set_memory_limit("1Gi")
    kubernetes.set_timeout(ingest, 600)

    validate = validate_data(raw_data=ingest.outputs["raw_data"])
    validate.set_retry(2)
    validate.set_memory_request("512Mi")
    validate.set_memory_limit("1Gi")
    kubernetes.set_timeout(validate, 600)

    prepare = prepare_features(raw_data=ingest.outputs["raw_data"])
    prepare.after(validate)  # Gate : attendre la validation des données
    prepare.set_retry(2)
    prepare.set_memory_request("1Gi")
    prepare.set_memory_limit("2Gi")
    kubernetes.set_timeout(prepare, 900)

    drift = detect_drift(
        reference_data=prepare.outputs["train_data"],
        current_data=prepare.outputs["test_data"],
        ks_alpha=ks_alpha,
        psi_threshold=psi_threshold,
        drift_share=drift_share,
        fail_on_drift=True,
    )
    drift.set_memory_limit("1Gi")

    train = train_model(
        raw_data=ingest.outputs["raw_data"],
        train_data=prepare.outputs["train_data"],
        test_data=prepare.outputs["test_data"],
        mlflow_uri=mlflow_uri,
        kfp_run_id=dsl.PIPELINE_JOB_ID_PLACEHOLDER,
    )
    train.after(drift)
    train.set_retry(2)
    train.set_memory_request("2Gi")
    train.set_memory_limit("3Gi")
    train.set_cpu_request("500m")
    train.set_caching_options(enable_caching=False)
    kubernetes.set_timeout(train, 1800)

    evaluate = evaluate_model(
        train_data=prepare.outputs["train_data"],
        test_data=prepare.outputs["test_data"],
        model=train.outputs["model"],
        mlflow_uri=mlflow_uri,
    )
    evaluate.set_retry(2)
    evaluate.set_memory_request("1Gi")
    evaluate.set_memory_limit("2Gi")
    kubernetes.set_timeout(evaluate, 900)

    model_validation = validate_model(
        model=train.outputs["model"],
        train_data=prepare.outputs["train_data"],
        test_data=prepare.outputs["test_data"],
    )
    model_validation.set_memory_limit("1Gi")

    register = register_model(
        model=train.outputs["model"],
        mlflow_uri=mlflow_uri,
    )
    register.after(evaluate, model_validation)
    register.set_memory_request("512Mi")
    register.set_memory_limit("1Gi")
    register.set_caching_options(enable_caching=False)
    kubernetes.set_timeout(register, 600)


if __name__ == "__main__":
    compiler.Compiler().compile(
        pipeline_func=scoring_pipeline,
        package_path="scoring_pipeline.yaml",
    )
    print("Pipeline compilé : scoring_pipeline.yaml")
