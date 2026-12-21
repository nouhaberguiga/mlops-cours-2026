"""Composants KFP partagés par les orchestrateurs."""

from pipelines.scoring_pipeline import (
    MLFLOW_URI,
    PIPELINE_IMAGE,
    detect_drift,
    evaluate_model,
    ingest_data,
    prepare_features,
    register_model,
    train_model,
    validate_data,
    validate_model,
)

__all__ = [
    "MLFLOW_URI",
    "PIPELINE_IMAGE",
    "ingest_data",
    "validate_data",
    "prepare_features",
    "detect_drift",
    "train_model",
    "evaluate_model",
    "validate_model",
    "register_model",
]
