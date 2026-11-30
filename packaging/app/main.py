"""API FastAPI de scoring avec ONNX."""

import json
import os
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, create_model

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.dataset_config import load_config

cfg = load_config(ROOT / "dataset.yaml")

with (ROOT / "packaging/model/metadata.json").open(encoding="utf-8") as f:
    metadata = json.load(f)

API_VERSION = os.getenv("APP_VERSION", "1.0.0")
MODEL_VERSION = os.getenv("MODEL_VERSION", str(metadata["model_version"]))
THRESHOLD = float(metadata["threshold"])
POSITIVE_CLASS = str(metadata["positive_class"])

session = ort.InferenceSession(
    str(ROOT / "packaging/model/model.onnx"),
    providers=["CPUExecutionProvider"],
)

schema_fields = {}
for name in cfg.numeric:
    schema_fields[name] = (float, Field(...))
for name in cfg.categorical:
    schema_fields[name] = (str, Field(...))

PredictionInput = create_model(
    "PredictionInput",
    __config__=ConfigDict(extra="forbid"),
    **schema_fields,
)

BatchInput = create_model(
    "BatchInput",
    __config__=ConfigDict(extra="forbid"),
    instances=(list[PredictionInput], Field(..., min_length=1)),
)

app = FastAPI(
    title="Credit Scoring API",
    version=API_VERSION,
)

@app.get("/health")
def health():
    return {"ok": True, "status": "healthy", "model_loaded": True}

@app.get("/metadata")
def get_metadata():
    return {**metadata, "dataset": cfg.name, "api_version": API_VERSION}

@app.get("/version")
def get_version():
    return {"version": API_VERSION, "model_version": MODEL_VERSION}

@app.post("/predict")
def predict(payload: BatchInput):
    predictions = []

    for instance in payload.instances:
        values = instance.model_dump()
        feeds = {}

        for name in cfg.numeric:
            feeds[name] = np.array([[values[name]]], dtype=np.float64)

        for name in cfg.categorical:
            feeds[name] = np.array([[values[name]]], dtype=object)

        probabilities = session.run(["probabilities"], feeds)[0]
        probability_positive = float(probabilities[0][1])
        is_positive = probability_positive >= THRESHOLD

        predictions.append({
            "probability": probability_positive,
            "prediction": int(is_positive),
        })

    return {
        "predictions": predictions,
        "threshold": THRESHOLD,
        "positive_class": str(cfg.positive_class),
    }
