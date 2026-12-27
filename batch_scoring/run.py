"""Batch scoring from S3 using the promoted MLflow Champion model."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import urlparse

import boto3
import numpy as np
import onnxruntime as ort
import pandas as pd
from pydantic import ConfigDict, Field, ValidationError, create_model

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "packaging" / "model"
MODEL_PATH = MODEL_DIR / "model.onnx"
METADATA_PATH = MODEL_DIR / "metadata.json"
SUITE_PATH = ROOT / "gx" / "expectations" / "scoring_contract.json"


def s3_location(uri: str) -> tuple[str, str]:
    parsed = urlparse(uri)
    if parsed.scheme != "s3" or not parsed.netloc or not parsed.path.strip("/"):
        raise ValueError(f"URI S3 invalide : {uri}")
    return parsed.netloc, parsed.path.lstrip("/")


def make_validator(cfg: Any):
    numeric = Annotated[float | None, Field(strict=True, allow_inf_nan=False)]
    categorical = Annotated[str | None, Field(strict=True, min_length=1)]

    fields = {
        **{column: (numeric, ...) for column in cfg.numeric},
        **{column: (categorical, ...) for column in cfg.categorical},
    }
    return create_model(
        "BatchInstance",
        __config__=ConfigDict(extra="forbid"),
        **fields,
    )


def convert_csv_row(row: dict[str, Any], cfg: Any) -> dict[str, Any]:
    converted = {}
    for column in cfg.numeric:
        value = row[column]
        if value is None or str(value).strip() == "":
            converted[column] = None
        else:
            converted[column] = float(value)

    for column in cfg.categorical:
        value = row[column]
        converted[column] = None if value is None or str(value) == "" else str(value)

    return converted


def load_rules(columns: list[str], path: Path = SUITE_PATH) -> list[tuple[str, dict]]:
    """Bornes et modalités du Lab 3 (suite GX), limitées aux variables d'entrée."""
    suite = json.loads(path.read_text(encoding="utf-8"))
    kinds = ("expect_column_values_to_be_between", "expect_column_values_to_be_in_set")
    return [
        (e["type"], e["kwargs"])
        for e in suite["expectations"]
        if e["type"] in kinds and e["kwargs"]["column"] in columns
    ]


def check_domain(row: dict[str, Any], rules: list[tuple[str, dict]]) -> None:
    """Applique le contrat ligne par ligne, sans la tolérance « mostly » des lots."""
    errors = [f"{column} : valeur manquante" for column, value in row.items() if value is None]
    for kind, kwargs in rules:
        column = kwargs["column"]
        value = row[column]
        if value is None:
            continue
        if kind.endswith("in_set"):
            if value not in kwargs["value_set"]:
                errors.append(f"{column} : modalité inconnue {value!r}")
        elif not kwargs["min_value"] <= value <= kwargs["max_value"]:
            errors.append(f"{column} : {value} hors bornes")
    if errors:
        raise ValueError(" ; ".join(errors))


def score_rows(rows: list[dict[str, Any]], session: ort.InferenceSession,
               cfg: Any) -> np.ndarray:
    feed = {
        column: np.array([[row[column]] for row in rows], dtype=np.float64)
        for column in cfg.numeric
    }
    feed |= {
        column: np.array([[row[column] or ""] for row in rows], dtype=object)
        for column in cfg.categorical
    }
    (probabilities,) = session.run(["probabilities"], feed)
    return probabilities[:, 1]


def run() -> None:

    input_uri = os.environ["INPUT_S3_URI"]
    output_uri = os.environ["OUTPUT_S3_URI"]
    rejects_uri = os.environ["REJECTS_S3_URI"]
    chunk_size = int(os.getenv("CHUNK_SIZE", "500"))
    if chunk_size < 1:
        raise ValueError("CHUNK_SIZE doit être supérieur à zéro.")

    sys.path.insert(0, str(ROOT))
    from src.dataset_config import load_config

    cfg = load_config(ROOT / "dataset.yaml")

    # Exporter le modèle actuellement promu sous l'alias Champion.
    subprocess.run(
        [sys.executable, str(ROOT / "packaging" / "app" / "export_onnx.py")],
        cwd=ROOT,
        check=True,
    )

    with METADATA_PATH.open(encoding="utf-8") as file:
        metadata = json.load(file)

    threshold = float(metadata["threshold"])
    model_version = str(metadata["model_version"])
    session = ort.InferenceSession(
        str(MODEL_PATH),
        providers=["CPUExecutionProvider"],
    )
    validator = make_validator(cfg)
    rules = load_rules(cfg.features)

    s3 = boto3.client(
        "s3",
        endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
        region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
    )
    input_bucket, input_key = s3_location(input_uri)
    output_bucket, output_key = s3_location(output_uri)
    rejects_bucket, rejects_key = s3_location(rejects_uri)

    started = time.perf_counter()
    run_timestamp = os.getenv(
        "BATCH_RUN_TIMESTAMP",
        datetime.now(UTC).isoformat(),
    )

    input_rows = scored_rows = rejected_rows = 0
    output_columns = [
        *cfg.features,
        "row_number",
        "probability",
        "prediction",
        "model_version",
        "scored_at",
    ]
    reject_columns = [*cfg.features, "row_number", "error"]

    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        local_input = temp / "input.csv"
        local_output = temp / "predictions.csv"
        local_rejects = temp / "rejects.csv"

        s3.download_file(input_bucket, input_key, str(local_input))

        header = pd.read_csv(local_input, nrows=0).columns.tolist()
        expected = list(cfg.features)
        if len(header) != len(set(header)) or set(header) != set(expected):
            missing = sorted(set(expected) - set(header))
            extra = sorted(set(header) - set(expected))
            raise ValueError(
                f"Schéma CSV invalide. Colonnes manquantes={missing}, "
                f"colonnes supplémentaires={extra}"
            )

        # Créer les fichiers même si aucune ligne valide/rejetée.
        pd.DataFrame(columns=output_columns).to_csv(local_output, index=False)
        pd.DataFrame(columns=reject_columns).to_csv(local_rejects, index=False)

        for chunk in pd.read_csv(
            local_input,
            chunksize=chunk_size,
            dtype=str,
            keep_default_na=False,
        ):
            valid_rows: list[dict[str, Any]] = []
            valid_numbers: list[int] = []
            rejected: list[dict[str, Any]] = []

            for offset, raw in enumerate(chunk.to_dict(orient="records")):
                row_number = input_rows + offset + 2
                try:
                    converted = convert_csv_row(raw, cfg)
                    validated = validator.model_validate(converted)
                    check_domain(validated.model_dump(), rules)
                    valid_rows.append(validated.model_dump())
                    valid_numbers.append(row_number)
                except (ValueError, ValidationError) as exc:
                    rejected.append({
                        **raw,
                        "row_number": row_number,
                        "error": str(exc),
                    })

            if valid_rows:
                probabilities = score_rows(valid_rows, session, cfg)
                predictions = (probabilities >= threshold).astype(int)

                results = pd.DataFrame(valid_rows)
                results["row_number"] = valid_numbers
                results["probability"] = probabilities
                results["prediction"] = predictions
                results["model_version"] = model_version
                results["scored_at"] = run_timestamp
                results[output_columns].to_csv(
                    local_output, mode="a", header=False, index=False
                )
                scored_rows += len(valid_rows)

            if rejected:
                pd.DataFrame(rejected)[reject_columns].to_csv(
                    local_rejects, mode="a", header=False, index=False
                )
                rejected_rows += len(rejected)

            input_rows += len(chunk)

        s3.upload_file(str(local_output), output_bucket, output_key)
        s3.upload_file(str(local_rejects), rejects_bucket, rejects_key)

    duration = time.perf_counter() - started
    metrics = {
        "event": "batch_scoring_completed",
        "input_rows": input_rows,
        "scored_rows": scored_rows,
        "rejected_rows": rejected_rows,
        "model_version": model_version,
        "duration_seconds": round(duration, 4),
        "rows_per_second": round(input_rows / duration, 2) if duration else 0,
        "input_uri": input_uri,
        "output_uri": output_uri,
        "rejects_uri": rejects_uri,
    }
    print(json.dumps(metrics, ensure_ascii=False), flush=True)

    if input_rows != scored_rows + rejected_rows:
        raise RuntimeError("Erreur de comptage : certaines lignes sont perdues.")


if __name__ == "__main__":
    run()
