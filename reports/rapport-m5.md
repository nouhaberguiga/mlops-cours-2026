# Rapport — Lab 5 : serving avec KServe

Binôme : TODO · Dataset : german-credit · Modèle : `scoring-model` v9
Seuil de décision servi : 0.3182

## 1. Résumé

L'API de scoring a été déployée avec KServe en mode Knative, à partir de l'image Docker `localhost:5001/scoring-api:2.0.0`. L'accès aux prédictions est assuré par la passerelle Kourier sur le port 30080.

L'autoscaling Knative est configuré entre 0 et 5 pods, avec une cible de 200 requêtes/s, une fenêtre de 60 secondes et un délai de scale-down de 30 secondes. Le déploiement Canary a permis de tester la version 2.0.0 à 10 % du trafic, puis de la promouvoir à 100 %.

## 2. Benchmark de latence

Résultats Locust sur l'endpoint POST `/predict`.

| Run | Requêtes | RPS | P50 (ms) | P95 (ms) | P99 (ms) | Erreurs (%) |
|---|---:|---:|---:|---:|---:|---:|
| run_100_final | 16093 | 137.23 | 420 | 1200 | 2100 | 0.07 |
| run_500_final | 23797 | 133.06 | 3200 | 6200 | 7100 | 0.46 |
| run_1000_final | 9992 | 50.61 | 11000 | 60000 | 67000 | 4.10 |

Point de saturation :

À 100 utilisateurs, le débit maximal observé est de 137.23 requêtes/s avec une latence P95 de 1.2 seconde. À 500 utilisateurs, le débit reste proche, mais la latence augmente fortement. À 1000 utilisateurs, le débit tombe à 50.61 requêtes/s et le P95 atteint 60 secondes. Ces résultats montrent une saturation importante à forte concurrence.

Le débit maximal observé parmi ces trois tests est de 137.23 requêtes/s.

### Résultats détaillés des tests de charge

| Run | Requêtes | Échecs | Requêtes/s | Latence moyenne (ms) | P95 (ms) | Taux d'échec (%) |
|---|---:|---:|---:|---:|---:|---:|
| run_100 | 16093 | 11 | 137.23 | 508.67 | 1200 | 0.07 |
| run_500 | 23797 | 109 | 133.06 | 3396.96 | 6200 | 0.46 |
| run_1000 | 9992 | 410 | 50.61 | 17713.26 | 60000 | 4.10 |

## 3. Scale-up observé

| Run | Pods (max observé) | CPU moyen par pod | Temps pour atteindre ce nombre de pods | Requêtes/s | Latence moyenne (ms) | P95 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| run_100 | Non mesuré | Non mesuré | Non mesuré | 137.23 | 508.67 | 1200 |
| run_500 | Non mesuré | Non mesuré | Non mesuré | 133.06 | 3396.96 | 6200 |
| run_1000 | Non mesuré | Non mesuré | Non mesuré | 50.61 | 17713.26 | 60000 |

Configuration de l'autoscaler :
- MinReplicas : 0 (configuration initiale autoscaling).
- MaxReplicas : 5.
- Métrique : RPS.
- Cible : 200 requêtes/s.
- Fenêtre : 60 secondes.
- Scale-down delay : 30 secondes.
- Ressources demandées : 200m CPU et 256Mi mémoire par pod.
- Limites : 1 CPU et 512Mi mémoire par pod.

Scale-to-zero : délai exact non mesuré.
Démarrage à froid : durée exacte non mesurée.

## 4. Analyse canary

La nouvelle version 2.0.0 a été déployée avec `canaryTrafficPercent: 10`, l'ancienne version conservant 90 % du trafic.

Les routes dédiées ont été vérifiées :
- `latest-${ISVC_HOST}` : HTTP 200, version 2.0.0, modèle 9.
- `prev-${ISVC_HOST}` : HTTP 200, ancienne version 1.0.0.

Le comptage automatisé des versions sur 200 requêtes n'a pas permis de confirmer précisément le ratio 90/10 : l'ancienne API ne renvoie pas le champ `api_version` dans `/metadata`. Le comptage a donc affiché seulement les réponses v2 identifiées.

Décision : promotion de la version 2.0.0 à 100 % après vérification de l'accessibilité des deux versions. L'état final de l'InferenceService était `READY=True`, `LATEST=100` et la révision active `scoring-model-predictor-00003`.

## 5. Points d'amélioration

- Augmenter ou ajuster la capacité maximale des réplicas après des tests sur une machine disposant de davantage de ressources.
- Réévaluer la cible de 200 requêtes/s en fonction de la capacité réelle de chaque pod.
- Optimiser le temps de réponse de l'API et le traitement ONNX.
- Envisager le batching pour améliorer le débit.
- Collecter systématiquement le nombre de pods, le CPU, la mémoire et les délais de scale-up pendant les benchmarks.
- Améliorer le monitoring et vérifier les erreurs HTTP pendant les tests de charge.

## 6. Comparatif des serveurs et bonus batch (optionnel)

Les serveurs BentoML et Triton ainsi que le test batch ne sont pas inclus dans les mesures réalisées. Aucun résultat n'est inventé.

| Serveur | Protocole | P50 (ms) | P95 (ms) | P99 (ms) | Image | Mémoire du pod |
|---|---|---|---|---|---|---|
| FastAPI + ONNX Runtime (`scoring-model`) | `/predict` (version non confirmée) | 420* | 1200* | 2100* | Non confirmée | Non mesurée |
| BentoML + scikit-learn | Non testé | — | — | — | — | — |
| Triton + ONNX Runtime | Non testé | — | — | — | — | — |

*Valeurs issues du benchmark final à 100 utilisateurs ; elles ne permettent pas d'identifier à elles seules la version de l'image testée.

Bonus batch : non testé.
