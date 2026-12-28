## Organisation du binôme

**Option A — Dépôt commun**

Nous avons choisi de travailler dans un dépôt GitHub commun.

- **Dépôt de référence :** https://github.com/nouhaberguiga/mlops-cours-2026
- **Membre 1 :** Sarra Weslati (@sarraWeslati)
- **Membre 2 :** Nouha Berguiga (@nouhaberguiga)

Les deux membres contribuent au même projet à travers des branches
de travail, des commits et des pull requests relues par le partenaire.

# Cours MLOps — repo du cours (2026)

Repo de travail du cours **Machine Learning Operations** (36 h, cycle ingénieur informatique).
Vous le copiez au Lab 0 et vous y travaillez **jusqu'à la soutenance** : chaque lab y ajoute
une brique, et le résultat final est votre mini-projet.

> [!NOTE]
> **En binôme**, deux organisations au choix : un repo commun (un membre le crée à partir de
> celui-ci, bouton **Use this template** ou fork, l'autre le clone) ou deux repos coordonnés
> (chacun crée le sien). Ajoutez votre partenaire et l'enseignant comme collaborateurs.
> Détails : Lab 0, étape 3.

## Démarrage

```bash
git clone git@github.com:VOTRE_USER/mlops-cours-2026.git && cd mlops-cours-2026
make prefetch    # avant la séance : images du socle (~3 Go)
make up          # cluster kind + registry + stockage S3 (SeaweedFS) + MLflow
make pf          # accès depuis le poste : S3 :8333, filer :8888, MLflow :5000
uv sync          # environnement Python du cours (Python 3.12)
```

Puis suivez le [Lab 0](labs/m0-setup/README.md) jusqu'au bout : `make check-m0` n'est vert
qu'une fois toutes ses étapes faites (bucket de test, smoke tests, premier commit).

Prérequis : Docker, kind, kubectl, helm, k9s, uv, git (installés au Lab 0).
**16 Go de RAM requis** à partir du Lab 2 (8 Go suffisent pour les Labs 0 et 1) : sinon,
prévenez l'enseignant dès la première séance (poste de l'école, VM, ou binôme équipé).

## Contenu

| Dossier | Rôle |
|---|---|
| `labs/` | Énoncés des 10 labs (0 à 9) et du mini-projet, scripts `check.sh` ([sommaire](labs/README.md)) |
| `infra/` | Installation des briques (`versions.env` = versions de référence) |
| `dataset.yaml`, `src/` | Contrat de données et code socle (credit scoring par défaut) |
| `docs/` | Gabarits du mini-projet : journal, ADR, dataset card, rapport, soutenance, syllabus |
| `rag/` | Projet Python isolé du Lab 9 (LLMOps) |
| `tools/` | Générateur PDF des énoncés, vérificateur énoncé ↔ fichiers |

Le reste (pipelines, API, manifests, monitoring…) est créé par vous, lab après lab.

## Le mini-projet en bref

Socle vérifié par `make check-m0` … `make check-m8` + une **extension personnelle** par étudiant
+ soutenance de 25 minutes avec **défi en direct**. Jalons : J0 (fin S3), J1 (fin S8),
J2 (fin S11), tag `final` 48 h avant la soutenance. Tout est dans
[`labs/m10-capstone/README.md`](labs/m10-capstone/README.md).

> [!TIP]
> Au jalon J1, remplacez ce README par celui de votre projet (le sommaire du cours reste dans
> `labs/README.md`).

## Signaler une erreur

Ouvrez une *issue* sur le repo du cours (`mlops-itbs-2026/mlops-cours-2026`) ; les corrections par
pull request sont bienvenues, en particulier pour le troubleshooting et les versions d'outils.

---

# Mini-projet — Credit Scoring

## Cas d'usage

Développer une solution de scoring de crédit permettant de prédire le risque
de défaut de paiement d'un demandeur à partir de ses caractéristiques
financières et personnelles.

Le projet utilise le dataset Statlog German Credit.

## Architecture

La solution MLOps comprend :
- DVC pour la gestion des données et des versions.
- Python et Scikit-learn pour la préparation et l'entraînement.
- MLflow pour le suivi des expériences et des modèles.
- Une API pour exposer les prédictions.
- Docker et Kubernetes pour le déploiement.
- Des outils de monitoring et de gouvernance.

## Données

- Dataset : German Credit.
- Source : UCI Machine Learning Repository.
- Nombre de lignes : 1 000.
- Nombre de variables explicatives : 20.
- Cible : `credit_risk`.
- Classe positive : `bad`.

## Modèle et résultats

Le projet utilise un modèle de classification supervisée.
La métrique principale de sélection est ROC-AUC.
Les résultats détaillés sont disponibles dans les rapports du projet.

## Extensions

Les extensions personnelles des deux membres seront précisées au jalon S8.

## Équipe

- Sarra Weslati — @sarraWeslati
- Nouha Berguiga — @nouhaberguiga

## Démo

La démonstration présentera le pipeline MLOps, le déploiement du modèle
et les fonctionnalités développées.

## Démarrage rapide

```bash
make up
make pf
uv sync
uv run --no-sync dvc repro

```
