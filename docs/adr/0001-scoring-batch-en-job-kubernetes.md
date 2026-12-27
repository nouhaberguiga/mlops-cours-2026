# ADR-0001 — Exécuter le scoring batch dans un Job Kubernetes

- **Statut :** proposé
- **Date :** 2026-12-27
- **Auteur(s) :** @nouhaberguiga
- **Relu par :** @sarraWeslati (à relire)
- **Périmètre :** extension ext/batch-scoring
- **Liens :** énoncé labs/m10-capstone

## Contexte

Il faut scorer un fichier entier de demandes à côté du service en ligne, avec le modèle
`scoring-model@champion`, sur un poste aux ressources limitées.

## Options envisagées

| Option | Avantages | Inconvénients |
|---|---|---|
| Job Kubernetes | Léger, rejouable, aucun composant en plus | Pas de planification ni d'historique intégrés |
| Pipeline KFP | Traçabilité, enchaînement d'étapes | Kubeflow Pipelines consomme de la mémoire |
| Appels à l'API ligne à ligne | Réutilise le service en ligne | Charge le service, un appel par ligne |

## Décision

Nous utilisons un Job Kubernetes qui lit le fichier sur S3, le traite par morceaux et écrit
les prédictions et les rejets. Raison principale : le coût en ressources le plus faible.

## Conséquences

- **Positives :** service en ligne non sollicité, mêmes prédictions que l'API (testé).
- **Négatives / dette acceptée :** lancement manuel ; le modèle est converti en ONNX à chaque
  exécution.
- **Vérification :** tests/test_batch_scoring.py ; débit à mesurer sur un fichier 100 fois plus gros.
