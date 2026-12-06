# Rapport — Lab 5 : Serving avec KServe

Binôme : non renseigné  
Dataset : german-credit  
Modèle : `scoring-model`, MLflow version `7`  
Seuil de décision servi : `0.3182`  
Date : 1 décembre 2026

## 1. Résumé

Le modèle de scoring a été déployé avec KServe dans un InferenceService
nommé `scoring-model`, en mode Knative, accessible via Kourier sur
`http://localhost:30080`.

L'autoscaling Knative KPA a été configuré avec un maximum de cinq réplicas.
Le déploiement Canary a permis de tester la version API 2.0.0 avec une
répartition de 90/10, avant sa promotion. La version finale utilise
l'image Docker 2.0.2, qui corrige le port d'écoute attendu par Knative.

## 2. Benchmark de latence

Les mesures proviennent des fichiers CSV générés par Locust.
Les tests portent sur les requêtes POST `/predict`.

| Run | Requêtes | RPS | P50 (ms) | P95 (ms) | P99 (ms) | Erreurs (%) |
|---|---:|---:|---:|---:|---:|---:|
| run_100 | 54489 | 919.8 | 64 | 120 | 140 | 0.00 |
| run_500 | 104034 | 864.5 | 350 | 470 | 550 | 0.00 |
| run_1000 | 104825 | 851.2 | 830 | 1100 | 1100 | 0.00 |

### Analyse des résultats

Le débit maximal observé est de 919.8 requêtes/s lors du test à 100
utilisateurs. Lorsque la charge augmente, le débit reste relativement
stable, mais la latence augmente fortement.

Le P99 passe de 140 ms à 100 utilisateurs à 1100 ms à 1000 utilisateurs.
Cela indique une dégradation des temps de réponse sous forte charge.
Le débit semble plafonner autour de 850 à 920 requêtes/s.

Les fichiers CSV affichent un taux d'erreur de 0 % pour les trois runs.

## 3. Scale-up observé

L'autoscaling utilisé est le Knative Pod Autoscaler (KPA).

Configuration observée :
- Nombre minimum de réplicas : 1.
- Nombre maximum de réplicas : 5.
- Métrique de scaling : concurrence.
- Cible de concurrence configurée : 10.
- Pourcentage de cible : 70 %.

Pendant les observations précédentes, le nombre de pods a augmenté de
2 à 5, puis a diminué jusqu'à 1 après la réduction du trafic.

| Observation | Pods |
|---|---:|
| Nombre initial observé | 2 |
| Maximum observé | 5 |
| Nombre après réduction de charge | 1 |

Les mesures détaillées du CPU moyen par pod et du temps exact de scale-up
n'ont pas été conservées.

### Scale-to-zero et démarrage à froid

Le scale-to-zero n'a pas été validé expérimentalement dans cette
configuration : `minReplicas` est resté à 1 pour maintenir le service
disponible pendant les tests et le déploiement Canary.

Le délai de démarrage à froid n'a donc pas été mesuré.

## 4. Analyse Canary

La version API 2.0.0 a été déployée comme nouvelle révision de
l'InferenceService `scoring-model`.

La répartition configurée était :
- Version 1.0.0 : 90 %.
- Version 2.0.0 : 10 %.

Sur un échantillon de 1000 requêtes, la répartition observée était :
- Version 1.0.0 : 899 requêtes, soit 89.9 %.
- Version 2.0.0 : 101 requêtes, soit 10.1 %.

Cette répartition est cohérente avec la configuration 90/10.

La version 2.0.0 a ensuite été promue à 100 %. Une correction technique
du port d'écoute a conduit à construire l'image 2.0.2. La révision finale
`scoring-model-predictor-00005` utilise cette image et reçoit 100 % du trafic.

Les tests finaux de `/health`, `/version`, `/metadata` et `/predict`
ont réussi via Kourier.

## 5. Points d'amélioration

- Mesurer précisément le CPU et la mémoire pendant chaque benchmark.
- Enregistrer le nombre de pods et le temps de scale-up pour chaque run.
- Réaliser un test dédié au scale-to-zero et mesurer le démarrage à froid.
- Comparer les métriques de concurrence et de RPS pour choisir la stratégie
  d'autoscaling la plus adaptée.
- Étudier l'augmentation des ressources ou l'optimisation du traitement
  lorsque la charge dépasse 500 utilisateurs.
- Réaliser plusieurs répétitions de chaque benchmark pour comparer
  les résultats et réduire l'effet des variations ponctuelles.

## 6. Conclusion

Le Lab 5 a permis de déployer le modèle de scoring avec KServe et Knative,
de tester son comportement sous différentes charges et de mettre en place
un déploiement Canary.

Le service final est opérationnel, avec une révision Ready et 100 % du
trafic dirigé vers l'image 2.0.2. Les tests de prédiction et les contrôles
principaux de déploiement ont réussi.

Le scale-to-zero et certaines mesures détaillées de monitoring restent
des améliorations possibles.
