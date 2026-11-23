"""Vérification de l'équivalence entre Scikit-learn et ONNX."""

import json
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import mlflow
import mlflow.sklearn
import numpy as np
import onnxruntime as ort

from src.dataset_config import load_config

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "packaging" / "model"

# Charger les métadonnées de l'export
metadata = json.loads((MODEL_DIR / "metadata.json").read_text())
threshold = float(metadata["threshold"])
model_name = metadata["model_name"]
version = metadata["model_version"]

# Charger la configuration et les données de test
cfg = load_config(ROOT / "dataset.yaml")
X, y = cfg.read_xy(ROOT / "data" / "processed" / "test.csv")

# Charger exactement la version exportée
mlflow.set_tracking_uri("http://localhost:5000")
sk_model = mlflow.sklearn.load_model(
    f"models:/{model_name}/{version}"
)

# Prédictions Scikit-learn
positive_index = list(sk_model.classes_).index(1)
sk_proba = sk_model.predict_proba(X)[:, positive_index]

# Préparer les entrées ONNX
session = ort.InferenceSession(
    str(MODEL_DIR / "model.onnx"),
    providers=["CPUExecutionProvider"],
)

feed = {}

for col in cfg.numeric:
    feed[col] = X[col].to_numpy(dtype=np.float64).reshape(-1, 1)

for col in cfg.categorical:
    values = X[col].where(X[col].notna(), "").astype(str)
    feed[col] = values.to_numpy(dtype=object).reshape(-1, 1)

# Récupérer les probabilités ONNX
outputs = session.get_outputs()
prob_output = next(
    (o.name for o in outputs if "prob" in o.name.lower()),
    outputs[-1].name,
)
onnx_result = session.run([prob_output], feed)[0]

if isinstance(onnx_result, list):
    onnx_result = np.asarray(onnx_result)

onnx_result = np.asarray(onnx_result)

if onnx_result.ndim == 2:
    onnx_proba = onnx_result[:, 1]
else:
    onnx_proba = onnx_result.reshape(-1)

# Comparaison
max_diff = float(np.max(np.abs(sk_proba - onnx_proba)))
sk_decisions = (sk_proba >= threshold).astype(int)
onnx_decisions = (onnx_proba >= threshold).astype(int)
same_decisions = bool(np.array_equal(sk_decisions, onnx_decisions))

print("\n===== VÉRIFICATION ONNX =====")
print(f"Modèle : {model_name}, version {version}")
print(f"Nombre de lignes : {len(X)}")
print(f"Seuil : {threshold:.6f}")
print(f"Différence maximale des probabilités : {max_diff:.10f}")
print(f"Décisions identiques : {same_decisions}")

if max_diff < 1e-4 and same_decisions:
    print("\nSUCCÈS : équivalence ONNX / Scikit-learn validée !")
else:
    print("\nÉCHEC : équivalence non validée.")
    raise SystemExit(1)
