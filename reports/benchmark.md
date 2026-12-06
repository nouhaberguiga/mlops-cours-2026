# Benchmark de latence — german-credit, modèle v7

1000 appels par backend, après 10 appels de chauffe · x86_64 · Python 3.12.3

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---|---|---|
| sklearn_pipeline | 4.630 | 5.747 | 6.899 |
| onnx_python | 0.103 | 0.131 | 0.204 |
| onnx_batch_100 | 0.397 | 0.469 | 0.678 |

Accélération ONNX vs scikit-learn (P50, 1 ligne) : x44.8
