# Runbooks — Service de scoring

Une section par alerte de `monitoring/scoring-alerts.yaml`. Chaque section répond à trois questions : qu'est-ce que ça veut dire, comment confirmer, que faire.

Les commandes supposent un accès au cluster Kubernetes et aux services de monitoring.

## ScoringHighLatency

**Signification** : la latence P95 de `/predict` dépasse 200 ms depuis 5 minutes.

**Confirmer** : dashboard `scoring-overview`, rangée « SLO », panneau P95 ; comparer avec le RPS et le CPU des pods (rangée « Infra »).

```promql
histogram_quantile(0.95, sum by (revision, le) (rate(ml_inference_latency_seconds_bucket{namespace="scoring"}[5m])))
```

**Agir** :
- Une seule révision lente (canary) : `uv run python monitoring/canary_analysis.py`, puis rollback si la décision le demande.
- Toutes les révisions lentes et CPU saturé : vérifier que l'autoscaler a ajouté des pods (`kubectl get kpa -n scoring`), augmenter `maxReplicas` ou la limite CPU par un commit.
- Lots très gros (`/predict` avec des centaines d'instances) : vérifier le client et `MAX_BATCH`.

## ScoringErrorBudgetBurn

**Signification** : le budget d'erreur du SLO de disponibilité (99,5 % de requêtes sans 5xx) se consomme 14,4 fois (fenêtre 1 h) ou 6 fois (fenêtre 6 h) trop vite. Critique.

**Confirmer** :

```promql
sum by (revision, code) (rate(http_requests_total{namespace="scoring",handler="/predict"}[5m]))
```

Logs dans Grafana Explore, source Loki :

```logql
{namespace="scoring", container="kserve-container"} |= "Error"
```

**Agir** :
- Erreurs sur la seule révision canary : rollback immédiat (`uv run python -m pipelines.gitops rollback --push`).
- Erreurs partout après un déploiement : revenir à l'image précédente par un commit.
- Pods qui redémarrent (`kubectl get pods -n scoring`) : exécuter `kubectl describe pod` et vérifier notamment les erreurs OOMKilled.

## ScoringDataDrift

**Signification** : le CronJob Kubernetes `scoring-drift` recherche le dernier workspace Airflow valide dans le bucket S3 `airflow-data`.

Un workspace est considéré comme valide lorsqu'il contient :
- `data/processed/train.csv`
- `data/processed/test.csv`

Le détecteur compare ces deux jeux de données à l'aide de tests statistiques et du PSI (Population Stability Index). Une feature est déclarée en drift lorsque les conditions configurées dans `params.yaml` sont satisfaites.

Le traitement est exécuté uniquement lorsqu'un nouveau workspace est détecté.

**Confirmer** :

Vérifier le CronJob et les Jobs :

```bash
kubectl get cronjob,jobs -n monitoring
```

Consulter les logs du dernier Job :

```bash
kubectl logs -n monitoring job/<nom-du-job>
```

Consulter les métriques dans Prometheus :

```promql
ml_drift_current_rows{model="scoring-model"}
```

```promql
sum(ml_drift_detected{model="scoring-model"})
```

```promql
max(ml_drift_score{model="scoring-model"})
```

Interprétation :
- `ml_drift_current_rows` : nombre d'observations du jeu courant.
- `ml_drift_detected` : indicateur de drift par feature (1 = drift, 0 = pas de drift).
- `ml_drift_score` : PSI par feature.

**Agir** :
- Vérifier d'abord la qualité des données (bug d'un client, changement d'unité) : un drift n'est pas toujours un changement de population.
- En cas de changement réel de population : étudier les résultats, déclencher le ré-entraînement continu (Lab 6), puis suivre le canary du nouveau modèle (`monitoring/canary_analysis.py`).
- En cas de faux positif répété : vérifier le nombre d'observations et les seuils configurés dans `params.yaml`.
- Si aucun nouveau workspace n'est détecté : vérifier que le pipeline Airflow produit bien une nouvelle exécution et dépose les fichiers attendus dans S3.

## ScoringDriftJobStale

**Signification** : le mécanisme de surveillance du drift ne fonctionne plus correctement.

Le CronJob `scoring-drift` est programmé toutes les 30 minutes. Cependant, un Job peut se terminer normalement sans republier de métriques lorsqu'aucun nouveau workspace Airflow n'est disponible.

Par conséquent, l'ancienneté des métriques Pushgateway ne doit pas être utilisée seule pour conclure à une panne du CronJob.

**Confirmer** :

```bash
kubectl get cronjob,jobs -n monitoring
```

Vérifier le dernier Job et ses logs :

```bash
kubectl describe cronjob scoring-drift -n monitoring
```

```bash
kubectl logs -n monitoring job/<nom-du-job>
```

**Agir** :
- Image absente du registry : vérifier l'image `localhost:5001/scoring-drift:lab7-auto`.
- Secret S3 absent : vérifier `s3-credentials` dans le namespace `monitoring`.
- Échec de connexion S3 : vérifier `AWS_ENDPOINT_URL` et le service `s3` dans le namespace `storage`.
- Échec Pushgateway : vérifier le service `prometheus-pushgateway` dans `monitoring`.
- Aucun nouveau workspace : vérifier l'exécution du pipeline Airflow et la présence des fichiers CSV dans le bucket S3.
- Relancer manuellement un Job :

```bash
kubectl create job scoring-drift-manual-$(date +%s) \
  --from=cronjob/scoring-drift \
  -n monitoring
```

## ScoringPositiveRateShift

**Signification** : le taux de décisions positives (ici : refus de crédit) des 5 dernières minutes s'écarte de plus de 10 points de celui des 6 dernières heures.

**Confirmer** : dashboard, rangée « Modèle » : taux de refus global et par groupe sensible.

Le score moyen a-t-il bougé aussi ? Si oui : changement des demandes (voir le drift) ; si non : changement de seuil ou de version (comparer `ml_model_info` par révision).

**Agir** : drift → voir `ScoringDataDrift` ; nouvelle version → analyse du canary ; écart concentré sur un groupe sensible → prévenir le responsable conformité (Lab 8).

## ScoringNoReplicaAvailable

**Signification** : aucun pod de l'InferenceService `scoring-model` n'est prêt en production.

**Confirmer** :

```bash
kubectl get isvc,revisions,pods -n scoring
```

Vérifier également l'état de l'application Argo CD `scoring-prod`.

**Agir** : exécuter `kubectl describe pod` (image introuvable, sonde en échec, OOMKilled) ; corriger par un commit et laisser Argo CD synchroniser.

## Exploitation du dashboard staging

Le dashboard `scoring-overview-staging` permet de consulter les métriques de l'API instrumentée dans le namespace `scoring-staging`.

Il contient notamment :
- Les requêtes par seconde et la latence.
- Le taux de succès.
- Les prédictions et les scores.
- Les informations sur le modèle.
- Les ressources CPU et mémoire.
- Les métriques de drift : observations analysées, features en drift et PSI par feature.

Le dashboard staging est indépendant du dashboard de production `scoring-overview`.
