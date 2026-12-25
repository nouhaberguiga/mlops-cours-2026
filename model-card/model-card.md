# Model Card — scoring-model v7 : évaluation du risque de crédit

Binôme : à confirmer · Dataset : german-credit · Date : 25/12/2026
Statut : prototype pédagogique, non destiné à une décision réelle de crédit.

## 1. Détails du modèle

- **Nom / version** : `scoring-model`, alias `champion`, version MLflow 7.
- **Run MLflow** : `8c501a8af8264f41a33c5c8c4851fa1b`.
- **Type** : pipeline de prétraitement et régression logistique (`C=0.1`, `class_weight=balanced`).
- **Sortie et décision** : probabilité de la classe `bad` (risque de défaut). Refus si P(bad) >= 0.3182. Cette classe représente le risque, et non l'acceptation.
- **Artefacts** : modèle exporté en ONNX, opset 17. Image Docker durcie Distroless : `localhost:5001/scoring-api:1.0.0-distroless`.
- **Traçabilité** : MLflow pour le modèle et ses métriques ; DVC pour le suivi des données et paramètres ; Git pour le code. Hash ONNX : `2232279868cf4f2259189cf2b1e8ffe217fc4f0ebb528aea0eef9ea8d8c64ee2`.
- **Auteurs / contact** : équipe du projet MLOps ; coordonnées non documentées.
- **Licence du modèle** : non documentée.
- **Licence et citation des données** : CC BY 4.0. Hofmann, H. (1994). Statlog (German Credit Data). UCI Machine Learning Repository. DOI : 10.24432/C5NC77.

## 2. Usage prévu

- **Usage primaire** : expérimentation pédagogique de classification du risque de crédit et étude des mécanismes de gouvernance d'un modèle ML.
- **Utilisateurs visés** : étudiants, enseignants et personnes chargées d'évaluer le modèle dans un environnement de test.
- **Usages interdits** :
  - prendre automatiquement une décision réelle d'octroi ou de refus de crédit ;
  - déterminer des limites de crédit ou des conditions contractuelles pour des personnes réelles ;
  - utiliser le modèle sur d'autres populations, pays ou périodes sans validation ;
  - cibler ou défavoriser des personnes en fonction de leurs attributs sensibles ;
  - réutiliser ce modèle pour l'assurance, le logement ou d'autres décisions à fort impact.

## 3. Facteurs

- **Attributs sensibles étudiés** : âge (`age`, groupes <25 et >=25), situation personnelle (`personal_status`) et statut de travailleur étranger (`foreign_worker`).
- **Utilisation directe** : les trois attributs figurent parmi les variables d'entrée du modèle.
- **Proxies** :
  - âge : AUC 0.77 ; variables révélatrices : `housing` (0.69), `personal_status` (0.67), `employment` (0.63).
  - situation personnelle : AUC 0.71 ; variables révélatrices : `age` (0.64), `housing` (0.61), `employment` (0.61).
  - travailleur étranger : AUC 0.78 ; variables révélatrices : `duration` (0.77), `property_magnitude` (0.67), `purpose` (0.67).
- **Facteurs d'environnement** : données historiques allemandes de 1973–1975. Les pratiques de crédit, les conditions économiques et les populations actuelles peuvent être différentes.

## 4. Métriques

### Performance globale (jeu de test, seuil 0.3182)

| Métrique | Résultat |
|---|---:|
| ROC AUC | 0.8094 |
| Average Precision | 0.6463 |
| Recall | 0.8833 |
| Precision | 0.4206 |
| F1-score | 0.5699 |
| Accuracy | 0.6000 |
| Coût métier | 108 |
| Taux de refus | 63 % |

Le coût métier utilise la matrice définie dans `dataset.yaml` : 5 pour un faux négatif (accorder un crédit à un mauvais payeur) et 1 pour un faux positif (refuser un bon payeur).

Les références naïves « tout refuser » et « tout accepter » ne sont pas calculées dans les rapports disponibles.

### Performance par groupe

Les taux ci-dessous sont mesurés sur le jeu de test du champion v7.

#### Âge

| Groupe | n | Défaut réel | Refus [IC 95 %] | TPR | FPR | Coût/demande |
|---|---:|---:|---:|---:|---:|---:|
| <25 | 39 | 49 % | 77 % [63 % ; 90 %] | 95 % | 60 % | 0.44 |
| >=25 | 161 | 25 % | 60 % [52 % ; 67 %] | 85 % | 51 % | 0.57 |

#### Situation personnelle

| Groupe | n | Défaut réel | Refus [IC 95 %] | TPR | FPR | Coût/demande |
|---|---:|---:|---:|---:|---:|---:|
| female div/dep/mar | 61 | 33 % | 72 % [60 % ; 81 %] | 95 % | 61 % | 0.49 |
| male div/sep | 9 | 33 % | 67 % [33 % ; 100 %] | 100 % | 50 % | 0.33 |
| male mar/wid | 12 | 25 % | 83 % [57 % ; 100 %] | 67 % | 89 % | 1.08 |
| male single | 118 | 29 % | 56 % [46 % ; 65 %] | 85 % | 44 % | 0.53 |

#### Travailleur étranger

| Groupe | n | Défaut réel | Refus [IC 95 %] | TPR | FPR | Coût/demande |
|---|---:|---:|---:|---:|---:|---:|
| no | 6 | 17 % | 50 % [0 % ; 100 %] | 100 % | 40 % | 0.33 |
| yes | 194 | 30 % | 63 % [56 % ; 70 %] | 88 % | 53 % | 0.55 |

### Indicateurs d'équité

| Attribut | Demographic Parity Difference | Acceptance Rate Ratio | Equalized Odds Difference |
|---|---:|---:|---:|
| age | 0.173 | 0.572 | 0.094 |
| personal_status | 0.274 | 0.378 | 0.448 |
| foreign_worker | 0.134 | 0.732 | 0.126 |

Le ratio d'acceptation est inférieur à 0.8 pour les trois attributs. La règle des quatre cinquièmes est un indicateur de dépistage, et non une preuve juridique de discrimination.

## 5. Données d'évaluation

- **Taille** : 200 demandes, soit 20 % du dataset.
- **Séparation** : `test_size=0.2`, `random_state=42`.
- **Effectifs** : âge : 39 et 161 ; situation personnelle : 61, 9, 12 et 118 ; travailleur étranger : 6 et 194.
- **Limites** : les groupes de moins de 30 individus donnent des estimations très incertaines. Les groupes `male div/sep`, `male mar/wid` et `foreign_worker=no` doivent être interprétés avec prudence.
- Les intervalles de confiance et métriques calculés sur ce petit échantillon ne garantissent pas les performances sur une population réelle.

## 6. Données d'entraînement

- **Source** : Statlog German Credit Data, UCI Machine Learning Repository.
- **Période des données** : 1973–1975 ; publication UCI en 1994.
- **Taille du dataset source** : 1 000 demandes de crédit.
- **Licence** : CC BY 4.0.
- **Cible** : `credit_risk`, classe positive `bad`.
- **Représentativité** : données historiques allemandes, non représentatives de toutes les populations, institutions ou conditions économiques actuelles.
- **Qualité des attributs sensibles** : les catégories disponibles sont historiques et peuvent être imparfaites. Les groupes rares et le codage des catégories de situation personnelle limitent l'interprétation.

## 7. Analyse quantitative

### Disparités observées

Le groupe des moins de 25 ans présente un taux de refus de 77 %, contre 60 % pour les personnes de 25 ans et plus. La situation personnelle présente l'écart d'équité le plus important : ratio d'acceptation de 0.378 et Equalized Odds Difference de 0.448.

Ces écarts peuvent être liés aux attributs sensibles, aux variables corrélées et aux différences de risque observées dans les données. Ils ne démontrent pas, à eux seuls, une causalité.

### Stratégies d'atténuation

| Attribut | Stratégie | Coût | Variation du coût | Ratio d'acceptation | EO diff | Attribut sensible en production |
|---|---|---:|---:|---:|---:|---|
| age | champion | 108 | 0 % | 0.57 | 0.094 | oui |
| age | sans_attribut | 111 | +2.8 % | 0.60 | 0.094 | non |
| age | ThresholdOptimizer (accuracy) | 239 | +121.3 % | 0.94 | 0.025 | oui |
| age | ThresholdOptimizer (coût) | 114 | +5.6 % | 0.80 | 0.012 | oui |
| age | ExponentiatedGradient | 116 | +7.4 % | 0.83 | 0.118 | non |
| personal_status | champion | 108 | 0 % | 0.38 | 0.448 | oui |
| personal_status | sans_attribut | 119 | +10.2 % | 0.49 | 0.389 | non |
| personal_status | ThresholdOptimizer (accuracy) | 153 | +41.7 % | 0.74 | 0.471 | oui |
| personal_status | ThresholdOptimizer (coût) | 109 | +0.9 % | 0.44 | 0.333 | oui |
| personal_status | ExponentiatedGradient | 118 | +9.3 % | 0.64 | 0.333 | non |
| foreign_worker | champion | 108 | 0 % | 0.73 | 0.126 | oui |
| foreign_worker | sans_attribut | 107 | -0.9 % | 0.74 | 0.119 | non |
| foreign_worker | ThresholdOptimizer (accuracy) | 162 | +50 % | 0.95 | 0.508 | oui |
| foreign_worker | ThresholdOptimizer (coût) | 106 | -1.9 % | 0.75 | 0.119 | oui |
| foreign_worker | ExponentiatedGradient | 110 | +1.9 % | 0.71 | 0.141 | non |

**Décision** : aucune mitigation n'est retenue pour un déploiement réel. Le retrait d'une variable sensible ne supprime pas nécessairement les proxies. ThresholdOptimizer peut nécessiter l'attribut sensible au moment de la décision. ExponentiatedGradient évite son utilisation directe en production dans les expériences présentées, mais ne résout pas toutes les disparités.

### Explicabilité SHAP

L'explication globale utilise `LinearExplainer` sur la régression logistique, dans l'espace log-odds.

Principales variables :
1. `checking_status` : 0.534
2. `savings_status` : 0.2776
3. `duration` : 0.2563
4. `installment_commitment` : 0.2529
5. `credit_history` : 0.2474
6. `purpose` : 0.230
7. `personal_status` : 0.229
8. `credit_amount` : 0.2136

Rang des attributs sensibles : `personal_status` 7e, `age` 15e, `foreign_worker` 17e.

Cas locaux :
- Demande 819 : P(bad)=0.930, décision REFUS. Facteurs importants : montant du crédit, statut du compte courant et situation personnelle.
- Demande 160 : P(bad)=0.033, décision ACCORD. Facteurs favorables : absence de compte courant, faible engagement de mensualité et absence d'épargne connue.
- Demande 278 : P(bad)=0.317, décision ACCORD, très proche du seuil. La modification de l'âge vers le groupe <25 fait basculer la décision dans le test contrefactuel.

SHAP explique le comportement du modèle ; il ne démontre pas de relation causale.

## 8. Considérations éthiques

Les données reflètent des pratiques historiques de crédit et peuvent contenir des biais sociaux. Les attributs sensibles sont directement utilisés par le modèle et des variables indirectes peuvent également agir comme proxies.

Un faux négatif peut conduire à accorder un crédit à une personne présentant un risque de défaut ; un faux positif peut exclure injustement une personne solvable. Les deux types d'erreurs ont des conséquences financières et sociales.

Le modèle ne doit donc pas être utilisé comme décideur autonome. Une évaluation humaine, une justification compréhensible et un mécanisme de contestation seraient nécessaires dans tout système réel.

## 9. Mises en garde et recommandations

- Ne pas utiliser ce prototype pour prendre des décisions réelles de crédit.
- Ne pas supposer que la suppression d'un attribut sensible élimine la discrimination indirecte.
- Ne pas généraliser les résultats à d'autres populations ou périodes.
- Collecter des données représentatives et récentes avant tout nouvel entraînement.
- Réaliser une validation indépendante sur un échantillon plus large.
- Réévaluer régulièrement les performances, les biais, les dérives et les proxies.
- Prévoir une supervision humaine, une procédure de recours et une documentation des décisions.
- Étudier les obligations réglementaires et de protection des données avant toute mise sur le marché.

## 10. Sécurité de la chaîne

### Trivy

| Image | HIGH | CRITICAL |
|---|---:|---:|
| Image initiale | 64 | 0 |
| Image Distroless | 20 | 0 |

La migration vers l'image Distroless réduit le nombre de vulnérabilités HIGH de 68.75 %. Les vulnérabilités restantes doivent être analysées et traitées lorsque des correctifs sont disponibles.

### ModelScan

- Le pickle sûr de démonstration ne présente pas d'alerte.
- Le pickle malveillant est détecté : opérateur `system` du module `posix`, sévérité CRITICAL.
- Le rapport ONNX indique « No issues found », mais un élément est ignoré par ModelScan : cela ne constitue pas une preuve de sécurité de l'ONNX.

### Kubernetes RBAC et gestion des secrets

État non documenté dans cette version de la Model Card. Les vérifications RBAC et External Secrets doivent être ajoutées après exécution et validation des étapes correspondantes du Lab 8.

## 11. Cadre réglementaire

Cette section constitue une documentation pédagogique et ne remplace pas une analyse juridique.

Le système concerne l'évaluation du risque de crédit des personnes physiques. Sa qualification réglementaire et les obligations applicables doivent être analysées en fonction de son usage réel, de son déploiement et du cadre juridique en vigueur.

Le rapport `reports/compliance-ai-act.md` doit documenter la classification au regard de l'AI Act, les échéances applicables et les exigences pertinentes du RGPD, notamment l'article 22 concernant certaines décisions individuelles automatisées.

À la date de cette version, cette analyse réglementaire détaillée reste à compléter dans le rapport de conformité.

### Qualification au titre de l'AI Act

Un système d'IA destiné à évaluer la solvabilité ou établir le score de crédit de personnes physiques relève en principe de la catégorie des systèmes à haut risque (Annexe III, point 5(b) de l'AI Act), sous réserve des exceptions et conditions prévues par le règlement. Cette qualification dépend de l'usage réel du système. Le présent projet reste un prototype pédagogique et n'est pas utilisé pour prendre des décisions de crédit réelles.
