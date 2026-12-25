# Model Card — `scoring-model` v11 — Scoring du risque de crédit

**Responsable / binôme :** Non renseigné
**Dataset :** German Credit (`german-credit`)
**Date :** 25 décembre 2026
**Statut :** Prototype pédagogique — non validé pour une utilisation réelle en décision de crédit.

> Cette Model Card s'inspire de Mitchell et al., *Model Cards for Model Reporting* (FAT* 2019). Elle documente les caractéristiques, performances, limites, risques et mesures de sécurité du modèle.

## 1. Détails du modèle

- **Nom / version :** `scoring-model`, version 11, alias MLflow `champion`.
- **Run MLflow :** `928a273efa9e4ae3bebf2c52bb505c0c`.
- **Type :** Pipeline de classification supervisée comprenant un prétraitement des variables et un estimateur `LogisticRegression`.
- **Sortie et décision :** estimation du risque de crédit. La classe positive est `bad`. Si la probabilité estimée dépasse le seuil de 0.3182, la demande est classée à risque et la prédiction correspond à un refus. Ce seuil provient du paramètre `decision_threshold` du run MLflow.
- **Artefacts :** modèle exporté au format ONNX, opset 17. Empreinte SHA-256 : `7eb3faa3b827179eecb3cdcc67fa9c43927b4121cf72bdf6d5e676063c0b69ca`.
- **Image de déploiement :** image Docker durcie Distroless, exécutée avec un utilisateur non-root.
- **Traçabilité :** MLflow Model Registry, métadonnées dans `packaging/model/metadata.json` et historique Git. Aucun suivi DVC n'est documenté dans les preuves disponibles.
- **Auteurs / contact :** non renseignés.
- **Licence du code :** non renseignée.
- **Citation des données :** Hofmann, H. (1994), *Statlog (German Credit Data)*, UCI Machine Learning Repository, DOI : `10.24432/C5NC77`. Licence du dataset : CC BY 4.0.

## 2. Usage prévu

- **Usage primaire :** expérimentation pédagogique de classification du risque de crédit et étude des pratiques MLOps, de l'équité algorithmique et de l'explicabilité.
- **Utilisateurs visés :** étudiants, enseignants et personnes travaillant sur l'expérimentation et l'évaluation de modèles de machine learning.
- **Usages interdits ou hors périmètre :**
  1. Prendre automatiquement une décision réelle d'octroi ou de refus de crédit.
  2. Utiliser le score comme unique fondement d'une décision concernant une personne.
  3. Déployer le modèle sur une population ou dans un pays différent sans validation préalable.
  4. Présenter les résultats expérimentaux comme une preuve de conformité réglementaire.
  5. Utiliser les prédictions pour établir une appréciation générale de la valeur ou de la fiabilité d'une personne.

## 3. Facteurs

- **Attributs sensibles étudiés :**
  - `age`, regroupé en `<25` et `>=25`.
  - `personal_status`.
  - `foreign_worker`.
- **Utilisation directe :** oui. Ces trois attributs figurent parmi les variables d'entrée du modèle champion.
- **Importance SHAP globale :**
  - `personal_status` : 6e variable la plus importante, importance 0.229.
  - `foreign_worker` : 16e, importance 0.042.
  - `age` : 17e, importance 0.032.
- **Proxies détectés :**
  - Pour `age` : AUC 0.77 ; variables révélatrices : `housing`, `personal_status`, `employment`.
  - Pour `personal_status` : AUC 0.71 ; variables révélatrices : `age`, `housing`, `employment`.
  - Pour `foreign_worker` : AUC 0.78 ; variables révélatrices : `duration`, `property_magnitude`, `purpose`.
- **Facteurs d'environnement :** les résultats peuvent varier selon la population, la période, les pratiques de crédit, la qualité des données et la représentation des groupes.

Les tests de proxy montrent que retirer une variable sensible ne suffit pas nécessairement à éliminer l'information indirecte portée par les autres variables.

## 4. Métriques

### Performance globale

Évaluation sur 200 observations de test, avec un seuil de décision de 0.3182.

| Métrique | Résultat |
|---|---:|
| ROC AUC | 0.8094 |
| Average Precision | 0.6463 |
| Rappel | 88.33 % |
| Précision | 42.06 % |
| F1-score | 56.99 % |
| Accuracy | 60.00 % |
| Taux de refus | 57 % |
| Coût métier (`metrics.json`) | 108 |

La prédiction `bad` correspond à un refus. Le rappel élevé signifie que le modèle détecte une grande partie des cas de mauvais crédit, mais sa précision indique également un nombre important de refus parmi les cas qui ne sont pas mauvais.

À titre de référence, sur la base de 60 cas positifs et 140 cas négatifs dans le jeu de test, et de la matrice de coûts configurée (faux négatif : 5 ; faux positif : 1) :

| Stratégie naïve | Coût théorique |
|---|---:|
| Tout refuser | 140 |
| Tout accepter | 300 |

Le coût de 108 dans `metrics.json` est calculé selon l'évaluation du modèle. Le rapport Fairlearn indique un coût de référence de 109 ; ces deux valeurs proviennent de rapports distincts.

### Performance par groupe

Les résultats ci-dessous proviennent de `reports/fairness_baseline.txt`. TPR désigne le taux de vrais positifs et FPR le taux de faux positifs, pour la classe `bad`.

**Attribut : age**

| Groupe | n | Taux défaut | Taux refus | TPR | FPR | Coût moyen | IC 95 % du refus |
|---|---:|---:|---:|---:|---:|---:|---|
| <25 | 39 | 49 % | 67 % | 84 % | 50 % | 0.64 | [52 % ; 82 %] |
| >=25 | 161 | 25 % | 55 % | 85 % | 45 % | 0.52 | [46 % ; 63 %] |

**Attribut : personal_status**

| Groupe | n | Taux défaut | Taux refus | TPR | FPR | Coût moyen | IC 95 % du refus |
|---|---:|---:|---:|---:|---:|---:|---|
| female div/dep/mar | 61 | 33 % | 70 % | 95 % | 59 % | 0.48 | [57 % ; 80 %] |
| male div/sep | 9 | 33 % | 67 % | 100 % | 50 % | 0.33 | [33 % ; 100 %] |
| male mar/wid | 12 | 25 % | 58 % | 67 % | 56 % | 0.83 | [25 % ; 88 %] |
| male single | 118 | 29 % | 50 % | 79 % | 38 % | 0.57 | [39 % ; 59 %] |

**Attribut : foreign_worker**

| Groupe | n | Taux défaut | Taux refus | TPR | FPR | Coût moyen | IC 95 % du refus |
|---|---:|---:|---:|---:|---:|---:|---|
| no | 6 | 17 % | 33 % | 100 % | 20 % | 0.17 | [0 % ; 84 %] |
| yes | 194 | 30 % | 58 % | 85 % | 47 % | 0.56 | [50 % ; 65 %] |

Les groupes de très petite taille produisent des estimations incertaines. Les intervalles de confiance doivent être pris en compte dans l'interprétation.

### Indicateurs d'équité

| Attribut | DP diff. (refus) | DP ratio (refus) | Ratio d'acceptation | EO diff. |
|---|---:|---:|---:|---:|
| age | 0.114 | 0.829 | 0.745 | 0.050 |
| personal_status | 0.205 | 0.709 | 0.590 | 0.333 |
| foreign_worker | 0.249 | 0.572 | 0.626 | 0.267 |

Les trois ratios d'acceptation sont inférieurs au seuil indicatif de 0.80. La règle des 4/5 est un indicateur de dépistage et non une preuve juridique universelle de discrimination.

## 5. Données d'évaluation

- **Dataset :** German Credit.
- **Taille totale :** 1 000 observations.
- **Entraînement :** 800 observations.
- **Test :** 200 observations.
- **Découpage :** `test_size = 0.2`, `random_state = 42`.
- **Attributs sensibles étudiés :** `age`, `personal_status`, `foreign_worker`.
- **Limites statistiques :** certains groupes comprennent moins de 30 observations. Le groupe `foreign_worker = no` ne comprend que 6 observations. Les intervalles de confiance sont donc larges et les comparaisons doivent être interprétées avec prudence.
- **Limite de représentativité :** le jeu de test ne permet pas de garantir la généralisation à une population actuelle ou à un autre contexte géographique.

## 6. Données d'entraînement

- **Source :** UCI Machine Learning Repository, Statlog (German Credit Data).
- **Période des données :** 1973–1975.
- **Publication :** 1994.
- **Taille :** 1 000 observations.
- **Licence :** CC BY 4.0, selon la configuration du projet.
- **Cible :** `credit_risk`.
- **Classe positive :** `bad`.
- **Variables :** 7 variables numériques et 13 variables catégorielles.
- **Limites :** données anciennes, contexte historique spécifique et représentativité actuelle non démontrée. La qualité et la signification des attributs sensibles doivent être réévaluées avant tout nouvel usage.

## 7. Analyse quantitative

### Disparités observées

Les résultats Fairlearn mettent en évidence des différences de taux de refus et d'erreurs entre groupes. Les écarts sont particulièrement marqués pour `personal_status` et `foreign_worker`.

La suppression d'un attribut sensible ne garantit pas la disparition des disparités : les variables restantes peuvent conserver des informations indirectes sur les groupes.

### Comparaison des stratégies de mitigation

Les coûts sont comparés au coût de référence Fairlearn de 109.

| Attribut | Stratégie | Coût | Variation du coût | DP diff. | Ratio acc. | EO diff. | Attribut en production |
|---|---|---:|---:|---:|---:|---:|---|
| age | champion | 109 | 0.0 % | 0.114 | 0.75 | 0.050 | oui |
| age | sans attribut | 111 | +1.8 % | 0.154 | 0.60 | 0.094 | non |
| age | optimizer accuracy | 253 | +132.1 % | 0.015 | 0.98 | 0.090 | oui |
| age | optimizer coût | 115 | +5.5 % | 0.013 | 0.97 | 0.117 | oui |
| age | exponentiated gradient | 116 | +6.4 % | 0.065 | 0.83 | 0.118 | non |
| personal_status | champion | 109 | 0.0 % | 0.205 | 0.59 | 0.333 | oui |
| personal_status | sans attribut | 119 | +9.2 % | 0.172 | 0.49 | 0.389 | non |
| personal_status | optimizer accuracy | 161 | +47.7 % | 0.199 | 0.74 | 0.529 | oui |
| personal_status | optimizer coût | 102 | -6.4 % | 0.278 | 0.44 | 0.333 | oui |
| personal_status | exponentiated gradient | 118 | +8.3 % | 0.140 | 0.64 | 0.333 | non |
| foreign_worker | champion | 109 | 0.0 % | 0.249 | 0.63 | 0.267 | oui |
| foreign_worker | sans attribut | 107 | -1.8 % | 0.129 | 0.74 | 0.119 | non |
| foreign_worker | optimizer accuracy | 184 | +68.8 % | 0.034 | 0.96 | 0.576 | oui |
| foreign_worker | optimizer coût | 105 | -3.7 % | 0.088 | 0.82 | 0.136 | oui |
| foreign_worker | exponentiated gradient | 110 | +0.9 % | 0.144 | 0.71 | 0.141 | non |

Aucune stratégie n'est retenue comme solution de production. Les résultats illustrent des compromis entre équité, coût métier et utilisation des attributs sensibles.

### Explicabilité SHAP

Le modèle champion utilise un `LinearExplainer`. Les valeurs SHAP sont exprimées en log-odds.

Variables les plus importantes :
1. `checking_status` : 0.534.
2. `savings_status` : 0.278.
3. `installment_commitment` : 0.253.
4. `credit_history` : 0.247.
5. `purpose` : 0.230.
6. `personal_status` : 0.229.

Trois explications locales ont également été produites :
- Cas de refus net : probabilité de mauvais crédit de 0.877.
- Cas d'acceptation nette : probabilité de 0.031.
- Cas limite : probabilité de 0.317, proche du seuil de 0.3182.

Pour le cas limite, la modification individuelle de certains attributs sensibles peut inverser la classification. Il s'agit d'un signal contrefactuel du modèle, et non d'une preuve de causalité ou d'une conclusion juridique.

## 8. Considérations éthiques

- Le dataset peut refléter des biais historiques et des pratiques de crédit anciennes.
- L'utilisation directe d'attributs sensibles peut contribuer à des différences de traitement.
- Des variables non sensibles peuvent servir de proxies.
- Les erreurs de classification peuvent avoir des conséquences financières importantes pour les personnes concernées.
- Un refus injustifié peut limiter l'accès au crédit ; une acceptation injustifiée peut également exposer une personne à un risque financier.
- Les petits effectifs de certains groupes rendent les résultats d'équité moins fiables.
- Les métriques statistiques ne suffisent pas à démontrer l'absence de discrimination.

## 9. Mises en garde et recommandations

Ce modèle ne doit pas être utilisé seul pour prendre une décision réelle de crédit.

Avant tout usage opérationnel, il faudrait notamment :
1. Constituer un jeu de données récent, représentatif et juridiquement approprié.
2. Réaliser des audits d'équité sur des populations pertinentes et suffisamment nombreuses.
3. Évaluer les effets des variables sensibles et de leurs proxies.
4. Définir des seuils d'acceptabilité des écarts et des coûts.
5. Mettre en place une supervision humaine réelle et documentée.
6. Permettre l'explication, la contestation et le réexamen des décisions.
7. Effectuer un suivi régulier des performances et de la dérive des données.
8. Réaliser les analyses d'impact et les validations réglementaires applicables.

## 10. Sécurité de la chaîne

- **Image durcie :** `packaging/Dockerfile.distroless`, exécution non-root avec utilisateur 65532, sans shell.
- **Trivy :** l'image initiale présente 65 vulnérabilités HIGH et aucune CRITICAL au niveau OS. L'image Distroless présente 20 HIGH et aucune CRITICAL au niveau OS. Les vulnérabilités des dépendances Python sont suivies séparément.
- **ModelScan :** le rapport pickle identifie deux problèmes critiques dans les fichiers de démonstration. Ne jamais charger un pickle non fiable.
- **ONNX :** le résultat ModelScan indique que le format n'est pas pris en charge ; l'absence de détection ne constitue donc pas une garantie de sécurité.
- **RBAC :** `k8s/rbac-scoring.yaml` définit un ServiceAccount dédié avec accès `get` limité au secret `s3-credentials`. Les tests d'autorisation confirment le refus des permissions excessives.
- **KServe :** l'overlay de production configure le ServiceAccount `scoring-sa`. Son application au déploiement réel dépend de la synchronisation GitOps.
- **Gestion des secrets :** `k8s/mlflow-creds-source.yaml` configure External Secrets Operator pour synchroniser les credentials S3 depuis `storage` vers `scoring`.
- **Vérification ESO :** les deux clés ont été comparées par empreinte SHA-256 sans afficher leur contenu. La suppression du Secret cible a été suivie de sa recréation automatique.

Ces contrôles améliorent la sécurité technique, mais ne remplacent pas une politique complète de gestion des vulnérabilités, des incidents et des accès.

## 11. Cadre réglementaire

Pour un usage pédagogique, ce projet constitue un prototype expérimental et ne représente pas une certification de conformité réglementaire.

Pour un usage réel d'évaluation de la solvabilité de personnes physiques, le système relève en principe des systèmes à haut risque au sens de l'article 6(2) et de l'annexe III, point 5(b), du règlement européen AI Act (UE) 2024/1689, sous réserve de l'analyse des conditions et exceptions applicables.

Au 25 décembre 2026, le règlement modificatif (UE) 2026/1744 reporte au 2 décembre 2027 l'application des principales obligations relatives aux systèmes à haut risque de l'annexe III.

Le RGPD demeure applicable lorsque ses conditions territoriales et matérielles sont réunies :
- **Article 22 :** décisions individuelles fondées exclusivement sur un traitement automatisé produisant des effets juridiques ou affectant significativement une personne.
- **Article 35 :** analyse d'impact relative à la protection des données lorsque le traitement est susceptible d'engendrer un risque élevé.

La classification et les obligations applicables doivent être réévaluées avant tout déploiement réel.

Voir également le rapport détaillé : `reports/compliance-ai-act.md`.

## Références

- Mitchell et al. (2019), *Model Cards for Model Reporting*, FAT*.
- Hofmann, H. (1994), *Statlog (German Credit Data)*, UCI Machine Learning Repository, DOI : `10.24432/C5NC77`.
- Règlement (UE) 2024/1689 : https://eur-lex.europa.eu/eli/reg/2024/1689/oj
- Règlement (UE) 2026/1744 : https://eur-lex.europa.eu/eli/reg/2026/1744/oj
- RGPD, règlement (UE) 2016/679 : https://eur-lex.europa.eu/eli/reg/2016/679/oj
- Rapport de conformité du projet : `reports/compliance-ai-act.md`
