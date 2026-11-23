# Benchmark des backends de scoring

- Dataset : German Credit, 200 lignes
- Mesures : latence en millisecondes
- Scikit-learn et ONNX : mesures précédentes, 200 répétitions
- BentoML : endpoint HTTP, 200 répétitions

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---:|---:|---:|
| sklearn | 7.9136 | 19.5773 | 28.8803 |
| onnx | 0.8501 | 1.4825 | 2.7746 |
| onnx_bentoml | 13.4607 | 22.8505 | 33.8723 |
