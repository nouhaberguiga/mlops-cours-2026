import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TEST = ROOT / "data/processed/test.csv"
METADATA = ROOT / "packaging/model/metadata.json"
RESULTS = ROOT / "packaging/benchmarks/results.json"
REPORT = ROOT / "reports/benchmark.md"

BASE_URL = "http://localhost:3000"
ITERATIONS = 200

metadata = json.loads(METADATA.read_text())
features = metadata["features"]["numeric"] + metadata["features"]["categorical"]

df = pd.read_csv(TEST)
records = json.loads(df[features].to_json(orient="records"))

payload = json.dumps({"records": records}).encode("utf-8")

def predict_bentoml():
    request = urllib.request.Request(
        f"{BASE_URL}/predict",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        output = json.loads(response.read())
    if len(output) != len(records):
        raise RuntimeError("Nombre de prédictions incorrect")
    return output

def benchmark(function):
    for _ in range(20):
        function()

    durations = []
    for _ in range(ITERATIONS):
        start = time.perf_counter()
        function()
        durations.append((time.perf_counter() - start) * 1000)

    return {
        "P50_ms": round(float(np.percentile(durations, 50)), 4),
        "P95_ms": round(float(np.percentile(durations, 95)), 4),
        "P99_ms": round(float(np.percentile(durations, 99)), 4),
    }

print(f"Benchmark BentoML : {len(records)} lignes, {ITERATIONS} répétitions")
bentoml_result = benchmark(predict_bentoml)

results = json.loads(RESULTS.read_text())
results["bentoml_http"] = bentoml_result
RESULTS.write_text(json.dumps(results, indent=2))

rows = [
    ("sklearn", results["scikit_learn"]),
    ("onnx", results["onnx"]),
    ("bentoml", bentoml_result),
]

REPORT.parent.mkdir(parents=True, exist_ok=True)
with REPORT.open("w") as f:
    f.write("# Benchmark des backends de scoring\n\n")
    f.write(f"- Dataset : German Credit, {len(records)} lignes\n")
    f.write("- Mesures : latence en millisecondes\n")
    f.write("- Scikit-learn et ONNX : mesures précédentes, 200 répétitions\n")
    f.write("- BentoML : endpoint HTTP, 200 répétitions\n\n")
    f.write("| Backend | P50 (ms) | P95 (ms) | P99 (ms) |\n")
    f.write("|---|---:|---:|---:|\n")
    for name, metrics in rows:
        f.write(
            f"| {name} | {metrics['P50_ms']} "
            f"| {metrics['P95_ms']} | {metrics['P99_ms']} |\n"
        )

print(json.dumps(bentoml_result, indent=2))
print(f"Rapport créé : {REPORT}")
