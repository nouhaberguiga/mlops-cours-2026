# Rapport — Lab 6 : CI/CD/CT de bout en bout

Binôme : Nouha Berguiga et Sarra Weslati · Fork : `nouhaberguiga/mlops-cours-2026` · Dataset : `german-credit` ·
Image en prod à la fin du lab : `ghcr.io/nouhaberguiga/mlops-cours-2026/scoring-api:2.1.6` · `@champion` : v11

## 1. Architecture

```text
 CI   git push / fusion de PR ──► GitHub Actions : ruff, pytest, build, test de fumée
                                   ├─► GHCR : scoring-api:2.1.N                  (la CI pousse)
                                   └─► Git : k8s/overlays/staging, nouveau tag   (la CI pousse)
 CD   Argo CD ──► Git (main), toutes les 60 s                                    (Argo CD tire)
        ├─► scoring-staging / InferenceService scoring-model
        └─► scoring         / InferenceService scoring-model (canary KServe)
      nœuds kind ──► GHCR                                                 (les nœuds tirent)
 CT   Evidently ──► MLflow (rapport + lot) ──► webhook :8095        (le détecteur pousse)
        webhook ──► KFP ct-pipeline ──► MLflow Registry (@challenger, puis @champion)
        webhook ──► Git : packaging/model/ ──► CI ──► staging ──► canary prod   (le bot pousse)
```

Les trois chaînes ne communiquent que par Git. La CI n'a aucun accès au cluster : c'est Argo CD,
dans le cluster, qui tire l'état voulu.

## 2. Temps du cycle

| Étape | Début | Fin | Durée |
|---|---|---|---|
| Dérive détectée → run KFP lancé | 19:35:28 | 19:35:36 | 0 min 08 s |
| Pipeline CT (ingest → gate) | 19:35:36 | 19:41:20 | 5 min 44 s |
| Commit du modèle → image publiée (CI) | 19:41:40 | 19:43:59 | 2 min 19 s |
| Image publiée → staging servi | 19:43:59 | 19:45:57 | 1 min 58 s |
| Canary 10 % → promotion 100 % | 19:45:57 | 19:47:57 | 2 min 00 s |
| **Cycle complet** | 19:35:28 | 19:47:57 | **12 min 29 s** |

Quelle étape domine, et comment la raccourcir ? le pipeline CT
(ingest → gate), avec 5 min 44 s sur 12 min 29 s. Chaque composant KFP démarre un pod, et trois
composants du Lab 2 réinstallent `kfp` à leur démarrage : le mettre seulement dans l'image
(`install_kfp_package=False` partout) et donner plus de CPU au cluster raccourcirait cette étape.

Les heures de début et de fin sont celles des commits et du run KFP. La fin du cycle est le commit de
promotion : Argo CD l'applique à sa synchronisation suivante, en environ une minute. Le cycle s'est
déroulé sans aucune commande après la détection de la dérive.

La dérive simulée est x 1,7 et non x 2 : le lot x 2 a été refusé par le contrat de données (Lab 3).

## 3. Gates et décisions

- Gate de promotion (KFP, `promotion-gate`) : deux règles, évaluées sur les mêmes données récentes
  pour les deux modèles : ROC AUC du challenger ≥ 0,70 et coût métier ≤ celui du champion.
  Challenger v11 : ROC AUC 0.8094, coût 108 ; champion v10 : ROC AUC 0.8099, coût 113. Décision : promu.
  Les ROC AUC sont presque égaux : c'est le coût métier qui départage les deux modèles.
- Canary : 10 % du trafic, puis 50 prédictions sur la nouvelle révision, aucune erreur tolérée.
  Décision : promotion à 100 %.

## 4. Points d'attention

- **Webhook** : jeton obligatoire (`CT_WEBHOOK_TOKEN`, 401 sinon), écoute sur `127.0.0.1`
  seulement, un seul ré-entraînement à la fois et 10 minutes minimum entre deux.
- **Gate automatique** : elle protège d'un modèle moins bon, pas d'étiquettes corrompues dans les
  mêmes données. Pour un modèle de crédit, une validation humaine serait nécessaire avant la prod.
- **Retour arrière** : `gitops rollback` remet le canary à 0 % (trafic), restaure `@champion`
  (version notée dans `previous_champion`) et laisse un commit dans Git (historique).
- **Secrets** : le jeton du webhook est dans `.env`, ignoré par Git ; la CI utilise le
  `GITHUB_TOKEN` temporaire de chaque run, limité aux permissions déclarées par job.
- **Version de l'API** : la version servie vient de l'image (`APP_VERSION`, posée au build).
  Écrite en dur, elle faisait échouer le test de fumée et empêchait de distinguer deux révisions.
- **Contrat de données** : la gate Great Expectations du Lab 3 s'applique aussi au CT ; une dérive
  trop forte est refusée avant l'entraînement, comme une erreur de données.

## 5. Différences avec la prod

- Secrets dans un gestionnaire dédié (Vault, External Secrets) plutôt que dans `.env`.
- Bot dans le cluster, avec une identité limitée au dépôt, au lieu de tourner sur un poste avec
  nos droits Git.
- Pull request ouverte par le bot et approuvée par un humain, plutôt qu'un commit direct sur `main`.
- Staging et prod sur des clusters séparés ; sauvegarde et reprise après sinistre.
- Analyse du canary sur de vraies métriques (erreurs, latence, distribution des scores : Lab 7).
- Données réellement récentes, avec des étiquettes qui arrivent souvent des mois plus tard.
- Journal d'audit des promotions et suivi des métriques métier.

## 6. Captures d'écran

Canary de l'étape 8 (`gitops(prod): canary 10% 2.1.5`), 200 requêtes sur la passerelle, puis promotion :

```text
scoring   scoring-model   True   PREV 90   LATEST 10      179 "version":"2.0.1"   21 "version":"2.1.5"
scoring   scoring-model   True             LATEST 100     200 "version":"2.1.5"
```

