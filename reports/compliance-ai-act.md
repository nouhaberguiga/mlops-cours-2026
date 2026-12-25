# Rapport de conformité — AI Act et RGPD — `scoring-model` v7

Binôme : à compléter
Date : 25 décembre 2026
Système : scoring-model v7 — Logistic Regression — API scoring-api — InferenceService `scoring-model` — namespace `scoring`.

## 1. Classification du risque

### Usage pédagogique

Le système étudié est un prototype pédagogique développé dans le cadre du Lab 8 MLOps. Il utilise le jeu de données German Credit pour prédire le risque de crédit (`good` ou `bad`). Il n'est pas utilisé pour accorder ou refuser de véritables crédits et aucune décision réelle concernant une personne n'est prise.

Dans ce contexte, le projet constitue un exercice technique d'audit et de gouvernance. La qualification et les obligations applicables à un système commercial doivent toutefois être réévaluées en fonction de son usage réel et du champ d'application territorial de l'AI Act.

### Usage réel envisagé

Selon le règlement (UE) 2024/1689, Annexe III, point 5(b), les systèmes d'IA destinés à évaluer la solvabilité de personnes physiques ou à établir leur score de crédit sont classés parmi les systèmes à haut risque, à l'exception des systèmes utilisés pour détecter la fraude financière.

Ainsi, si ce modèle était utilisé par un établissement financier pour contribuer à des décisions réelles de crédit, il relèverait en principe de cette catégorie. Cette classification implique notamment des exigences de gestion des risques, de gouvernance des données, de documentation technique, de journalisation, de transparence, de supervision humaine et de robustesse.

### Calendrier réglementaire au 25 décembre 2026

Le règlement (UE) 2026/1744, dit Digital Omnibus on AI, modifie le calendrier d'application de l'AI Act.

- Les chapitres I et II s'appliquent depuis le 2 février 2025, sous réserve des dispositions dont la date a été modifiée.
- Les obligations du chapitre III, sections 1 à 3, concernant les systèmes à haut risque de l'Annexe III s'appliqueront à partir du 2 décembre 2027.
- Les obligations concernant les systèmes à haut risque relevant de l'Annexe I s'appliqueront à partir du 2 août 2028.

Ce report ne suspend pas les obligations déjà applicables au titre du RGPD.

### RGPD

L'article 22 du RGPD encadre les décisions individuelles fondées exclusivement sur un traitement automatisé produisant des effets juridiques ou affectant significativement une personne.

Dans le domaine du crédit, l'arrêt SCHUFA de la CJUE (C-634/21, 7 décembre 2023) précise qu'un score automatisé peut relever de cette disposition lorsqu'un tiers s'appuie de manière déterminante sur ce score pour prendre une décision contractuelle.

L'article 22 prévoit notamment, dans les cas où les exceptions sont applicables, des garanties telles que l'intervention humaine, la possibilité d'exprimer son point de vue et celle de contester la décision.

L'article 35 prévoit également une analyse d'impact relative à la protection des données (AIPD) lorsque le traitement est susceptible d'engendrer un risque élevé pour les droits et libertés des personnes.

## 2. Checklist AI Act

Le tableau suivant évalue les travaux réalisés dans le prototype. Les éléments techniques produits constituent des preuves d'audit, mais ne démontrent pas à eux seuls la conformité réglementaire d'un système réel.

| Obligation (système à haut risque) | Comment le projet y répond | Preuve |
|---|---|---|
| Gestion des risques (art. 9) | Analyse des risques liés aux vulnérabilités, aux biais, aux erreurs de prédiction et aux décisions injustifiées. Une procédure complète de gestion des risques sur tout le cycle de vie reste à formaliser. | `reports/trivy_full.txt`, `reports/fairness_baseline.txt`, `reports/fairness_mitigated.txt` |
| Données et gouvernance des données (art. 10) | Utilisation du jeu German Credit et analyse des attributs sensibles. Les limites de représentativité, les petits groupes et les variables proxy sont identifiés. Une gouvernance complète des données réelles reste nécessaire. | `dataset.yaml`, `governance/fairness_analysis.py`, `reports/fairness_baseline.json` |
| Documentation technique (art. 11) | Documentation du modèle, de sa version, de ses métriques, de ses usages prévus et de ses limites. | `model-card/model-card.md`, `packaging/model/metadata.json` |
| Journalisation (art. 12) | Traçabilité technique disponible via MLflow et les artefacts du projet. Une politique complète de conservation et d'exploitation des journaux de production reste à définir. | MLflow, `reports/`, métadonnées du modèle |
| Transparence (art. 13) | Explications globales et locales du comportement du modèle à l'aide de SHAP. Les explications destinées aux personnes concernées doivent encore être adaptées et validées. | `governance/explain.py`, `governance/explain_local.py`, `reports/explanations_local.md` |
| Contrôle humain (art. 14) | Les résultats SHAP permettent d'aider un opérateur à comprendre certaines prédictions. Aucun processus opérationnel de supervision humaine ou de contestation n'est actuellement démontré. | `reports/explanations_local.md` |
| Exactitude, robustesse, cybersécurité (art. 15) | Analyse Trivy, image Distroless, exécution non-root, analyse ModelScan et évaluation des performances. Des tests complémentaires de robustesse et de sécurité en production restent nécessaires. | `reports/trivy_full.txt`, `reports/trivy_distroless_full.txt`, `reports/modelscan_pickle.txt`, `reports/metrics.json` |

## 3. Preuves produites

### Sécurité

- `reports/trivy_full.txt` : analyse des vulnérabilités de l'image initiale.
- `reports/trivy_critical.txt` : synthèse des vulnérabilités HIGH et CRITICAL de référence.
- `reports/trivy_distroless_full.txt` : analyse de l'image durcie.
- `reports/trivy_distroless_critical.txt` : synthèse des vulnérabilités de l'image durcie.
- `packaging/Dockerfile.distroless` : définition de l'image durcie.
- `reports/modelscan_pickle.txt` : détection du pickle malveillant.
- `reports/modelscan_onnx.txt` : résultat de l'analyse ONNX.
- `reports/modelscan_pickle.json` : résultat structuré de l'analyse.

L'image durcie présente 21 vulnérabilités HIGH/CRITICAL cumulées selon le rapport de contrôle, contre 64 pour l'image initiale. Aucune vulnérabilité CRITICAL n'a été détectée dans les deux analyses.

ModelScan détecte une opération critique `posix.system` dans le pickle malveillant. L'analyse ONNX ne détecte aucun problème signalé, mais ModelScan indique que ce format est ignoré/non pris en charge : ce résultat ne constitue donc pas une preuve complète de sécurité ONNX.

### Équité

- `reports/fairness_baseline.txt` et `reports/fairness_baseline.json` : résultats Fairlearn pour les attributs sensibles.
- `reports/fairness_mitigated.txt` et `reports/fairness_mitigated.json` : comparaison des stratégies d'atténuation.

Les résultats montrent des disparités entre groupes, notamment selon l'âge et le statut personnel. Certains groupes ont de faibles effectifs, ce qui limite la fiabilité statistique des comparaisons.

Les stratégies d'atténuation présentent des compromis entre coût métier et équité. Aucune stratégie n'est déclarée prête à être déployée en production.

### Explicabilité

- `reports/shap_summary_bar.png` : importance globale des variables.
- `reports/shap_beeswarm.png` : distribution des contributions SHAP.
- `reports/shap_waterfall_refus_net.png` : explication d'un refus.
- `reports/shap_waterfall_acceptation_nette.png` : explication d'une acceptation.
- `reports/shap_waterfall_cas_limite.png` : analyse d'un cas proche du seuil.
- `reports/explanations_local.md` : interprétation des trois cas.

Les explications mettent notamment en évidence l'influence de `personal_status` et de l'âge dans certains cas. SHAP décrit les contributions du modèle, mais ne démontre pas une relation causale.

### Gouvernance et Kubernetes

- `model-card/model-card.md` : documentation du modèle et de ses limites.
- `k8s/base/isvc.yaml` : définition de l'InferenceService existant.
- `k8s/overlays/prod/kustomization.yaml` : configuration de l'environnement de production à examiner pour le changement de ServiceAccount.
- `k8s/rbac-scoring.yaml` : manifest RBAC attendu, à créer et appliquer.
- `k8s/mlflow-creds-source.yaml` : source des identifiants attendue pour External Secrets Operator, à créer et appliquer.

À la date du rapport, le RBAC et External Secrets Operator ne sont pas encore validés par les contrôles du Lab 8. Ils ne sont donc pas considérés comme des preuves de sécurité déjà obtenues.

## 4. Écarts identifiés

Plusieurs exigences ne sont pas démontrées par le prototype actuel.

### Écarts organisationnels et réglementaires

- Absence de procédure formelle et documentée de supervision humaine.
- Absence de mécanisme opérationnel permettant aux personnes concernées de contester une décision.
- Absence de comité de gouvernance ou d'éthique formellement constitué.
- Absence d'AIPD complète pour un traitement réel de données personnelles.
- Absence d'analyse d'impact sur les droits fondamentaux pour un déploiement relevant de l'article 27.
- Absence de démonstration d'une conservation réglementaire complète de la documentation et des journaux.
- Absence de procédure complète de suivi après mise en production et de notification des incidents.

### Limites techniques et statistiques

- Le jeu German Credit est un jeu historique et de taille limitée ; il ne représente pas nécessairement les populations actuelles.
- Certains groupes présentent des effectifs trop faibles pour permettre des conclusions statistiques solides.
- Des variables sensibles et des variables proxy influencent les prédictions.
- Les stratégies d'atténuation ne suppriment pas toutes les disparités.
- Les explications SHAP ne prouvent pas la causalité.
- Les analyses de vulnérabilités ne garantissent pas l'absence de failles.
- L'analyse ModelScan d'ONNX ne remplace pas une validation spécifique de ce format.

### Écarts Kubernetes

Le contrôle automatisé du Lab 8 indique que les éléments suivants restent à finaliser :

- Installation et disponibilité d'External Secrets Operator.
- Création et validation du SecretStore `course-secrets`.
- Synchronisation de l'ExternalSecret `s3-credentials`.
- Création et application du ServiceAccount `scoring-sa`, du Role et du RoleBinding.
- Vérification des permissions minimales du ServiceAccount.
- Configuration de l'overlay de production et déploiement effectif de l'InferenceService avec ce compte de service.

## 5. Recommandations

Avant tout déploiement réel d'un système de scoring de crédit, les mesures suivantes sont recommandées :

1. Réaliser une analyse d'impact relative à la protection des données conformément à l'article 35 du RGPD lorsque les conditions sont réunies.
2. Réaliser l'analyse d'impact sur les droits fondamentaux prévue par l'article 27 de l'AI Act pour les déployeurs concernés par l'Annexe III, points 5(b) et 5(c).
3. Mettre en place une supervision humaine effective, avec une procédure de révision et de contestation des décisions.
4. Renforcer la gouvernance des données : qualité, représentativité, provenance, documentation et contrôle des biais.
5. Réévaluer régulièrement les disparités entre groupes et documenter les compromis entre équité et performance.
6. Compléter les tests de robustesse, de sécurité et de dérive du modèle.
7. Finaliser le RBAC minimal et External Secrets Operator afin de limiter les privilèges et de sécuriser les identifiants.
8. Mettre en place une journalisation contrôlée, une politique de conservation et une procédure de gestion des incidents.
9. Organiser des audits périodiques indépendants et documenter les changements du modèle.
10. Vérifier les obligations d'enregistrement, d'évaluation de conformité et de surveillance applicables avant toute mise sur le marché ou mise en service dans le champ de l'AI Act.

Pour les crédits aux consommateurs dans l'Union européenne, il convient également de tenir compte de la directive (UE) 2023/2225, notamment de son article 18, paragraphe 8, relatif au droit de demander une intervention humaine, une explication compréhensible et un réexamen de l'évaluation de solvabilité automatisée. Sa date d'application est le 20 novembre 2026, sous réserve de sa transposition nationale.

**Conclusion :** le Lab 8 fournit une première base d'audit technique et documentaire du modèle `scoring-model` v7. Les analyses de sécurité, d'équité et d'explicabilité révèlent des risques qui doivent être traités avant tout usage réel. Le prototype ne constitue pas une preuve de conformité à l'AI Act ou au RGPD et ne doit pas être utilisé pour prendre des décisions réelles de crédit.

## Sources

1. Règlement (UE) 2024/1689 — Artificial Intelligence Act, notamment articles 9 à 15, 27, 43, 49, 72 et Annexe III, point 5(b).
   https://eur-lex.europa.eu/eli/reg/2024/1689/oj

2. Règlement (UE) 2026/1744 — Digital Omnibus on AI, notamment modification de l'article 113 de l'AI Act.
   https://eur-lex.europa.eu/eli/reg/2026/1744/oj

3. Règlement (UE) 2016/679 — RGPD, notamment articles 22 et 35.
   https://eur-lex.europa.eu/eli/reg/2016/679/oj

4. Cour de justice de l'Union européenne, arrêt du 7 décembre 2023, C-634/21, SCHUFA Holding (Scoring).
   https://eur-lex.europa.eu/legal-content/FR/TXT/?uri=CELEX:62021CA0634

5. Directive (UE) 2023/2225 relative aux contrats de crédit aux consommateurs, article 18.
   https://eur-lex.europa.eu/eli/dir/2023/2225/oj

6. Commission européenne — AI Act Service Desk, Annexe III, point 5(b), systèmes de scoring de crédit.
   https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3
