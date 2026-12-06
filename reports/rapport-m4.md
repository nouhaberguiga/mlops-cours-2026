# Rapport — Lab 4 : Packaging du modèle

**Binôme :** À compléter  
**Dataset :** `german-credit`  
**Modèle :** `scoring-model` — Version 7  
**Branche Git :** `lab/m4-packaging`

## 1. Comparatif des tailles

Les trois images Docker construites présentent des tailles différentes selon leur architecture et les dépendances embarquées.

| Image | Taille | CVE HIGH + CRITICAL |
|---|---:|---:|
| `scoring-api:naive` | 2,38 GB | 195 (192 HIGH, 3 CRITICAL) |
| `scoring-api:optimized` | 374 MB | 54 (54 HIGH, 0 CRITICAL) |
| `scoring-api:bentoml` | 978 MB | 97 (97 HIGH, 0 CRITICAL) |

L'image optimisée est nettement plus légère que l'image naïve. Elle utilise une image Python Slim, une construction multi-stage et un ensemble limité de dépendances nécessaires à l'exécution de l'API.

L'image BentoML est plus volumineuse que l'image optimisée, car elle embarque BentoML ainsi que les dépendances nécessaires à l'exécution du modèle scikit-learn.

## 2. Comparatif des latences

Le benchmark a été réalisé sur une machine x86_64 avec Python 3.12.3.

Chaque backend a été testé avec 1 000 appels après 10 appels de chauffe.

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---:|---:|---:|
| `sklearn_pipeline` | 4.630 | 5.747 | 6.899 |
| `onnx_python` | 0.103 | 0.131 | 0.204 |
| `onnx_batch_100` | 0.397 | 0.469 | 0.678 |

L'exécution ONNX sur une seule ligne présente une accélération de **44,8 fois en P50** par rapport au pipeline scikit-learn.

Le traitement par lots de 100 lignes permet également de traiter plusieurs observations dans un même appel.

## 3. Interprétation

### 3.1 Pourquoi l'image optimisée est-elle plus petite ?

L'image optimisée repose sur plusieurs techniques :

- Utilisation de `python:3.12-slim`, qui contient moins de composants système qu'une image Python complète.
- Construction multi-stage afin de séparer l'installation des dépendances de l'environnement final.
- Installation uniquement des bibliothèques nécessaires à l'exécution de l'API.
- Utilisation d'un fichier `.dockerignore` pour limiter le contexte de construction.
- Copie uniquement des fichiers nécessaires : modèle ONNX, métadonnées, configuration du dataset et code de l'API.

Elle atteint une taille de 374 MB contre 2,38 GB pour l'image naïve.

De plus, le conteneur optimisé utilise un utilisateur non privilégié (`UID 10001`) et possède un healthcheck.

### 3.2 Pourquoi ONNX est-il plus rapide que scikit-learn ?

ONNX (Open Neural Network Exchange) permet de représenter le modèle sous forme d'un graphe d'opérations standardisé.

L'exécution avec ONNX Runtime évite notamment une partie de la surcharge liée à l'exécution du pipeline Python et de ses composants scikit-learn.

Les résultats du benchmark confirment cette différence :

- Scikit-learn : P50 de 4,630 ms.
- ONNX : P50 de 0,103 ms.
- Accélération mesurée : 44,8 fois.

ONNX constitue donc une solution intéressante pour déployer un modèle lorsque la rapidité d'inférence est importante.

### 3.3 Que montrent les scans Trivy et ModelScan ?

**Trivy :**

Les scans ont été réalisés sur les trois images avec Trivy 0.75.0.

Les résultats montrent :

- Image naïve : 195 vulnérabilités HIGH ou CRITICAL, dont 3 CRITICAL.
- Image optimisée : 54 vulnérabilités HIGH, aucune CRITICAL.
- Image BentoML : 97 vulnérabilités HIGH, aucune CRITICAL.

L'image optimisée présente le nombre de vulnérabilités le plus faible. Cela confirme l'intérêt de limiter les composants et dépendances embarqués dans une image Docker.

**ModelScan :**

Plusieurs formats ont été testés :

- **ONNX :** ModelScan ignore le fichier ONNX. Il indique `Total skipped: 1`. Le format ONNX est déclaratif et ne repose pas sur la désérialisation d'un pickle.
- **Pickle normal :** `model.pkl` ne présente aucune vulnérabilité signalée.
- **Pickle malveillant :** `malicious.pkl` déclenche une détection CRITICAL. ModelScan identifie l'opérateur dangereux `system` du module `posix`.
- **Modèle MLflow Registry :** le modèle `model.skops` a été téléchargé avec succès. Skops identifie le type `numpy.dtype`.

Une incompatibilité a toutefois été constatée lors du scan du modèle Skops : ModelScan 0.8.8 rencontre l'erreur `module 'numpy.lib.format' has no attribute '_check_version'` avec NumPy 2.5.3. L'analyse de ce modèle n'est donc pas complète.

Cette expérience montre l'importance de contrôler les formats de sérialisation des modèles et de ne jamais charger un pickle provenant d'une source non fiable.

## 4. Choix recommandé

Pour ce projet de classification du risque de crédit, l'image recommandée pour la production est :

**`scoring-api:optimized`**

Ce choix repose sur plusieurs avantages :

1. Sa taille est la plus faible : 374 MB.
2. Elle présente le nombre de vulnérabilités le plus bas : 54 HIGH et aucune CRITICAL.
3. Elle utilise ONNX Runtime pour exécuter le modèle.
4. Elle fonctionne avec un utilisateur non privilégié.
5. Elle possède un healthcheck facilitant la surveillance du conteneur.
6. Elle expose une API FastAPI avec validation des données et documentation Swagger.

Les tests ont également confirmé que l'image peut être publiée dans un registry Docker local, récupérée avec `docker pull`, puis exécutée correctement.

Le test Kubernetes a confirmé que le cluster Kind peut récupérer directement l'image depuis le registry local et démarrer le Pod avec succès.

L'image BentoML constitue une alternative intéressante lorsque l'utilisation de BentoML et du pipeline scikit-learn est souhaitée. Cependant, elle est plus volumineuse et présente davantage de vulnérabilités HIGH que l'image optimisée.

## 5. Pistes d'amélioration

Plusieurs améliorations peuvent être envisagées :

- **Quantification INT8 :** réduire la taille du modèle ONNX et potentiellement améliorer les performances d'inférence.
- **Image Distroless :** utiliser une image contenant uniquement les composants nécessaires à l'exécution, afin de réduire davantage la surface d'attaque.
- **Init Container :** précharger ou préparer le modèle avant le démarrage de l'application dans Kubernetes.
- **Surveillance des vulnérabilités :** intégrer Trivy dans la pipeline CI/CD pour analyser automatiquement les images à chaque nouvelle construction.
- **Validation des modèles :** intégrer ModelScan et Skops dans le processus de contrôle des artefacts avant leur déploiement.
- **Amélioration de la compatibilité :** résoudre l'incompatibilité entre ModelScan et NumPy pour permettre l'analyse complète des modèles Skops.
- **Automatisation du déploiement :** intégrer la construction, les tests, le scan de sécurité et la publication des images dans une pipeline CI/CD.

## Conclusion

Ce laboratoire a permis de mettre en place un processus complet de packaging et de déploiement d'un modèle de Machine Learning.

Le modèle scikit-learn a été exporté au format ONNX, vérifié et intégré dans une API FastAPI. Trois stratégies de packaging ont été comparées : une image Docker naïve, une image optimisée et une image BentoML.

Les benchmarks ont démontré l'avantage d'ONNX Runtime en matière de latence, tandis que les scans de sécurité ont mis en évidence l'intérêt des images minimales et des formats de sérialisation maîtrisés.

Enfin, la publication dans le registry local et les tests sur Docker et Kubernetes ont confirmé que l'image optimisée est réutilisable dans un environnement de déploiement.

Ce travail constitue une étape importante vers l'automatisation du cycle de vie des modèles dans une démarche MLOps.
