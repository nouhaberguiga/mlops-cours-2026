# Lab 4 — Packaging du modèle de scoring

## 1. Objectif

L'objectif de ce laboratoire est de préparer le modèle de scoring du risque de crédit pour son déploiement. Le modèle est exporté au format ONNX, exposé par une API et intégré dans des images Docker.

## 2. Export ONNX et API

Le modèle champion a été exporté au format ONNX avec ses métadonnées.

La validation a été réalisée sur 200 lignes :
- Différence maximale entre les probabilités : 0.0000000873.
- Décisions identiques entre le modèle de référence et ONNX.

L'API expose les endpoints `/health`, `/metadata` et `/predict`.
Le endpoint `/predict` accepte les instances à scorer et renvoie une erreur HTTP 422 lorsqu'une colonne obligatoire manque.

## 3. Packaging Docker optimisé

L'image optimisée est disponible sous le tag `localhost:5001/scoring-api:1.0.0`.

Caractéristiques vérifiées :
- Taille : environ 456 Mo, inférieure à la limite de 500 Mo.
- Exécution avec un utilisateur non-root (`10001:10001`).
- HEALTHCHECK déclaré.
- Conteneur démarré et état healthy.
- Image récupérable depuis le registry local.

Une image naïve est également disponible sous `scoring-api:naive`.

## 4. Benchmark des backends

Les mesures ont été réalisées sur 200 lignes de test, avec 200 répétitions.

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---:|---:|---:|
| Scikit-learn | 7.9136 | 19.5773 | 28.8803 |
| ONNX Runtime | 0.8501 | 1.4825 | 2.7746 |
| BentoML HTTP | 13.4607 | 22.8505 | 33.8723 |

ONNX Runtime présente la latence la plus faible dans ces mesures. La mesure BentoML inclut le passage par l'endpoint HTTP.

## 5. Analyse de sécurité avec Trivy

Les images naïve et optimisée ont été analysées avec Trivy.

Résultats :
- Image naïve : 3 281 vulnérabilités détectées, dont 26 CRITICAL et 576 HIGH.
- Image optimisée : 248 vulnérabilités détectées, dont 0 CRITICAL et 54 HIGH.
- Réduction du nombre total de vulnérabilités détectées : environ 92,44 %.

L'image optimisée présente donc une surface de vulnérabilités détectées plus faible. Ces résultats ne signifient pas qu'elle est exempte de risques.

## 6. Analyse des modèles avec ModelScan et ONNX Checker

ModelScan 0.8.8 a détecté une opération dangereuse dans le pickle de démonstration :
- Fichier : `suspicious.pkl`.
- Sévérité : CRITICAL.
- Opérateur : `eval` du module `builtins`.

Concernant le modèle ONNX, ModelScan 0.8.8 ne prend pas en charge ce format et a ignoré le fichier. Une validation indépendante a donc été effectuée avec `onnx.checker.check_model`, qui s'est terminée avec succès.

Cette validation structurelle ne remplace pas une analyse de sécurité complète du modèle ONNX.

## 7. Packaging BentoML

Le service `CreditScoringService` utilise ONNX Runtime pour effectuer les prédictions.

Le Bento a été construit avec BentoML 1.4.39, puis l'image Docker suivante a été créée avec succès :

`scoring-api:bentoml`

L'existence de l'image a été vérifiée avec Docker.

## 8. Conclusion

Le laboratoire a permis d'exporter le modèle, de créer une API de scoring, de construire une image Docker optimisée et une image BentoML, de comparer les latences et d'effectuer des analyses de sécurité.

Les limites des outils ont été documentées, notamment l'absence de prise en charge du format ONNX par ModelScan 0.8.8.
