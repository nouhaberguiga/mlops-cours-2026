import json
import time
import numpy as np
import pandas as pd
import mlflow
import onnxruntime as ort

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEST = ROOT / "data/processed/test.csv"
ONNX = ROOT / "packaging/model/model.onnx"
METADATA = ROOT / "packaging/model/metadata.json"

mlflow.set_tracking_uri("http://localhost:5000")

print("Chargement du champion Scikit-learn...")
sk_model = mlflow.sklearn.load_model("models:/scoring-model/9")

df = pd.read_csv(TEST)
metadata = json.loads(METADATA.read_text())

numeric = metadata["features"]["numeric"]
categorical = metadata["features"]["categorical"]
features = numeric + categorical

X = df[features]
X_num = X[numeric].astype(float)
X_cat = X[categorical].astype(str)

session = ort.InferenceSession(str(ONNX), providers=["CPUExecutionProvider"])

onnx_inputs = {
    name: (
        X_num[[name]].to_numpy(dtype=np.float64)
        if name in numeric
        else X_cat[[name]].to_numpy(dtype=object)
    )
    for name in numeric + categorical
}

def predict_onnx():
    return session.run(None, onnx_inputs)

def predict_sklearn():
    return sk_model.predict_proba(X)[:, 1]

def benchmark(func, iterations=200):
    for _ in range(20):
        func()

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        func()
        times.append((time.perf_counter() - start) * 1000)

    return {
        "P50_ms": round(float(np.percentile(times, 50)), 4),
        "P95_ms": round(float(np.percentile(times, 95)), 4),
        "P99_ms": round(float(np.percentile(times, 99)), 4),
    }

print("\nVérification des prédictions...")
sk_probs = predict_sklearn()
onnx_outputs = predict_onnx()
onnx_probs = np.asarray(onnx_outputs[1])[:, 1]

print("Écart maximal :", float(np.max(np.abs(sk_probs - onnx_probs))))

print("\nBenchmark sur", len(X), "lignes - 200 répétitions")
results = {
    "scikit_learn": benchmark(predict_sklearn),
    "onnx": benchmark(predict_onnx),
}

print(json.dumps(results, indent=2))

output = ROOT / "packaging/benchmarks/results.json"
output.write_text(json.dumps(results, indent=2))
print("\nRésultats sauvegardés dans :", output)
