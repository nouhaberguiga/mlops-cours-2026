# Lab4 — Model Packaging and Deployment

## 1. Objectif
Packager le modèle de scoring du risque de crédit et préparer son déploiement sous forme d'API.

## 2. Modèle ONNX
- Modèle source : champion MLflow, version 9.
- Export réalisé avec ONNX.
- Vérification sur 200 observations.
- Écart maximal entre les probabilités : 0.0000000873.
- Décisions identiques entre Scikit-learn et ONNX.

## 3. API FastAPI
- API REST développée avec FastAPI.
- Endpoint /health : testé avec succès.
- Endpoint /metadata : disponible.
- Endpoint /predict : testé avec succès.
- Inférence réalisée avec ONNX Runtime.

## 4. Images Docker
Deux images ont été construites :
- credit-scoring:naive
- credit-scoring:optimized

L'image optimisée utilise Python slim, une construction multi-stage et un utilisateur non-root.

| Mesure | Naive | Optimized |
|---|---:|---:|
| Taille de l'image | 847 MB | 108 MB |
| Vulnérabilités détectées | 3281 | 248 |
| Critiques | 26 | 0 |
| Élevées | 576 | 54 |

Réduction de taille : environ 87.25 %.
Réduction des vulnérabilités détectées : environ 92.44 %.

Les images ont été publiées dans le registre local :
- localhost:5001/credit-scoring:naive
- localhost:5001/credit-scoring:optimized

## 5. Benchmark Scikit-learn / ONNX
Benchmark réalisé sur 200 observations avec 200 répétitions.

| Mesure | Scikit-learn | ONNX |
|---|---:|---:|
| P50 (ms) | 7.9136 | 0.8501 |
| P95 (ms) | 19.5773 | 1.4825 |
| P99 (ms) | 28.8803 | 2.7746 |

ONNX présente une latence médiane environ 9.3 fois plus faible.

## 6. BentoML
Un service BentoML a été développé pour exposer le modèle ONNX.
Le endpoint /predict a été testé avec une observation réelle et a retourné une prédiction.

## 7. Sécurité du modèle
ModelScan 0.8.8 :
- 11 composants analysés.
- 1 composant ignoré car non pris en charge.
- 0 problème détecté.
- Aucune erreur pendant le scan.

Le scan porte sur les composants pris en charge du modèle Scikit-learn téléchargé depuis MLflow. Le modèle ONNX n'a pas été analysé par ModelScan.

Trivy a détecté moins de vulnérabilités dans l'image optimisée. Les vulnérabilités restantes doivent être examinées avant toute mise en production.

## 8. Conclusion
Le modèle de scoring a été exporté au format ONNX, vérifié, exposé via FastAPI et BentoML, puis packagé dans deux images Docker publiées dans le registre local.

L'image optimisée présente une taille et un nombre de vulnérabilités détectées nettement inférieurs à ceux de l'image naïve. Le benchmark confirme également une latence d'inférence plus faible avec ONNX.
