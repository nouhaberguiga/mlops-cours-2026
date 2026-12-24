# Rapport — Lab 7 : monitoring du modèle de scoring

Binôme : Nouha Berguiga et Sarra Weslati

## 1. Architecture déployée

```text
trafic -> Kourier -> API (révisions Knative, /metrics + journal JSON)
  PodMonitor -> Prometheus -> Alertmanager -> webhook.site
                Prometheus, Loki -> Grafana
  Alloy -> Loki -> CronJob Evidently -> Pushgateway -> Prometheus
  calcul de dérive (poste) -> webhook CT -> Kubeflow -> Git -> Argo CD
```

Le cluster (10 Go) ne supporte pas Kubeflow et le monitoring ensemble : ils ont été
allumés l'un après l'autre. Pour le ré-entraînement, les demandes dérivées ont été
enregistrées dans un fichier, avec `train.csv` local comme référence.

## 2. Instrumentation et dashboard

| Métrique | Type | Labels | Question |
|---|---|---|---|
| http_requests_total | Counter | method, handler, code | trafic et erreurs |
| ml_inference_latency_seconds | Histogram | - | latence P95/P99 |
| ml_predictions_total | Counter | model, version, outcome | décisions et taux de refus |
| ml_prediction_score | Histogram | - | distribution des scores |
| ml_predictions_by_group_total | Counter | attribute, group, outcome | équité par groupe |
| ml_model_info | Info | model, versions, threshold | version servie |

Le dashboard `scoring-overview` est versionné et chargé dans Grafana. `check-m7` le
signale absent car il utilise la commande `test`, que l'image Grafana ne contient pas
(le fichier est bien présent dans `/tmp/dashboards`). Captures non jointes.

## 3. Alertes

| Alerte | Condition | Sévérité | Runbook |
|---|---|---|---|
| ScoringHighLatency | latence P95 > 200 ms pendant 5 min | warning | monitoring/runbooks.md |
| ScoringErrorBudgetBurn | burn rate du SLO 99,5 % sur plusieurs fenêtres | critical | monitoring/runbooks.md |
| ScoringDataDrift | une variable en dérive pendant 5 min | warning | monitoring/runbooks.md |
| ScoringPositiveRateShift | taux de refus 5 min à plus de 10 points de 6 h | warning | monitoring/runbooks.md |
| ScoringNoReplicaAvailable | aucun pod en production pendant 2 min | critical | monitoring/runbooks.md |
| ScoringDriftJobStale | job de dérive muet depuis 45 min | warning | monitoring/runbooks.md |

Un burn rate mesure la vitesse de consommation du budget d'erreur : il alerte vite sur
une panne grave et évite de réveiller l'équipe pour un pic isolé.

## 4. Démo drift → alerte → ré-entraînement

Dérive simulée : âge x 0,6 et montant x 2,5.

| Heure | Événement |
|---|---|
| 23:22 | début du trafic dérivé |
| 23:30 | job de dérive : age PSI 4,193, credit_amount PSI 1,458 (2 variables sur 20) |
| 23:37 | alertes ScoringDataDrift actives pour age et credit_amount |
| 23:47 | webhook CT : HTTP 202, run KFP bd17a9c1 |
| 23:52 | modèle v12 commité |
| 23:55 | image 2.1.12 en staging |
| 23:57 | canary 10 % en production |

## 5. Analyse du canary

Stable : v11 (image 2.1.9). Canary : v12 (image 2.1.12), 10 % du trafic.

| Garde-fou | Résultat |
|---|---|
| observabilité, volume (2828 / 316), erreurs (0 %), latence (4,8 ms) | PASS |
| scores : PSI 0,409 pour un maximum de 0,25 | FAIL |
| décisions : 62,2 % contre 57,7 % | PASS |

Décision : ROLLBACK, appliqué par Git. Le v12 avait passé la gate hors ligne, mais ses
scores en production s'écartent trop de ceux du v11. `@champion` a été remis sur le v11
par une commande séparée, MLflow n'ayant pas été joint pendant le rollback.

Canary défectueux (image 2.0.0 sans métriques) : observabilité FAIL, ROLLBACK.
État final : image 2.1.9, modèle v11, 100 % du trafic.

## 6. Améliorations à prévoir

- Plus de mémoire, ou un cluster séparé pour l'entraînement.
- Webhook de ré-entraînement dans le cluster, appelé par Alertmanager.
- Comparer les scores du challenger à ceux du champion dès la gate.
- Mesurer la performance avec les vrais remboursements quand ils arrivent.
