"""Export du modèle champion MLflow vers ONNX."""

import copy
import hashlib
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import mlflow
import numpy as np
from mlflow import MlflowClient
from skl2onnx import to_onnx
from skl2onnx.common.data_types import DoubleTensorType, StringTensorType
from skl2onnx.sklapi import CastTransformer
from sklearn.compose import ColumnTransformer

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT))

from src.dataset_config import load_config

MODEL_NAME = os.getenv("MODEL_NAME", "scoring-model")
MODEL_ALIAS = os.getenv("MODEL_ALIAS", "champion")
MODEL_DIR = ROOT / "packaging" / "model"

cfg = load_config(ROOT / "dataset.yaml")
mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))

client = MlflowClient()
mv = client.get_model_version_by_alias(MODEL_NAME, MODEL_ALIAS)
model = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}/{mv.version}")

print(f"Modèle chargé : {MODEL_NAME}, version {mv.version}")
print(f"Run ID : {mv.run_id}")
print(f"Type : {type(model).__name__}")

initial_types = [
    (c, DoubleTensorType([None, 1])) for c in cfg.numeric
] + [
    (c, StringTensorType([None, 1])) for c in cfg.categorical
]


def onnx_ready(pipeline):
    pipeline = copy.deepcopy(pipeline)
    pre = next(
        step for _, step in pipeline.steps
        if isinstance(step, ColumnTransformer)
    )

    if cfg.categorical:
        pre.named_transformers_["cat"].named_steps["impute"].missing_values = ""

    if cfg.numeric:
        num = pre.named_transformers_["num"]
        imputer = num.named_steps["impute"]
        scaler = num.named_steps["scale"]

        imputer.statistics_ = (
            imputer.statistics_ - scaler.mean_
        ) / scaler.scale_

        to_float32 = CastTransformer(
            dtype=np.float32
        ).fit(np.zeros((1, len(cfg.numeric))))

        num.steps = [
            ("scale", scaler),
            ("float32", to_float32),
            ("impute", imputer),
        ]

    return pipeline


onnx_model = to_onnx(
    onnx_ready(model),
    initial_types=initial_types,
    target_opset=17,
    options={"zipmap": False},
)

logged_threshold = client.get_run(mv.run_id).data.params.get(
    "decision_threshold"
)

if logged_threshold is not None:
    threshold = float(logged_threshold)
    threshold_source = "param decision_threshold du run"
else:
    k = 1.0
    if getattr(model.steps[-1][1], "class_weight", None) == "balanced":
        _, y = cfg.read_xy(ROOT / "data/processed/train.csv")
        k = (y == 0).sum() / (y == 1).sum()
    threshold = cfg.cost_threshold(float(k))
    threshold_source = "cfg.cost_threshold (repli)"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

onnx_path = MODEL_DIR / "model.onnx"
onnx_bytes = onnx_model.SerializeToString()
onnx_path.write_bytes(onnx_bytes)

metadata = {
    "dataset": cfg.name,
    "model_name": MODEL_NAME,
    "model_alias": MODEL_ALIAS,
    "model_version": str(mv.version),
    "run_id": mv.run_id,
    "target": cfg.target,
    "positive_class": str(cfg.positive_class),
    "threshold": round(threshold, 6),
    "threshold_source": threshold_source,
    "features": {
        "numeric": cfg.numeric,
        "categorical": cfg.categorical,
    },
    "onnx_opset": 17,
    "onnx_sha256": hashlib.sha256(onnx_bytes).hexdigest(),
    "exported_at": datetime.now(UTC).isoformat(timespec="seconds"),
}

(MODEL_DIR / "metadata.json").write_text(
    json.dumps(metadata, indent=2, ensure_ascii=False)
)

print(f"ONNX exporté : {onnx_path}")
print(f"Taille : {onnx_path.stat().st_size / 1024:.1f} kB")
print(
    f"Entrées : {len(cfg.numeric)} numériques + "
    f"{len(cfg.categorical)} catégorielles"
)
print(f"Seuil : {threshold:.3f} ({threshold_source})")
