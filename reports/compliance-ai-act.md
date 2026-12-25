# Rapport de conformité — AI Act et RGPD — `scoring-model` v11

**Binôme :** Non renseigné
**Date :** 25 décembre 2026
**Système :** API de scoring, KServe InferenceService `scoring-model`, namespace Kubernetes `scoring`.

## 1. Classification du risque

### Usage pédagogique

Dans le cadre de ce laboratoire, le modèle est utilisé à des fins pédagogiques : entraînement, évaluation, expérimentation, analyse de l'équité et démonstration des pratiques MLOps.

Cet usage expérimental ne constitue pas, à lui seul, un déploiement opérationnel de décision de crédit. Le projet ne doit donc pas être présenté comme une certification de conformité AI Act.

### Usage réel envisagé

Si le système était utilisé pour évaluer la solvabilité de personnes physiques ou établir leur score de crédit, il relèverait en principe de la catégorie des systèmes d'IA à haut risque, conformément à l'article 6(2) et à l'annexe III, point 5(b), du règlement (UE) 2024/1689.

L'exception concerne les systèmes utilisés exclusivement pour détecter les fraudes financières. Elle ne correspond pas à la finalité de ce projet.

### Échéances réglementaires

Au 25 décembre 2026 :

- Les dispositions générales et les pratiques interdites des chapitres I et II sont applicables depuis le 2 février 2025, sous réserve des exceptions et modifications introduites ultérieurement.
- Le règlement modificatif (UE) 2026/1744, publié le 24 juillet 2026, reporte l'application des principales obligations relatives aux systèmes à haut risque de l'annexe III au 2 décembre 2027.
- Le RGPD reste applicable indépendamment de ce report lorsque son champ territorial et matériel est rempli.

Le présent rapport constitue une analyse pédagogique et non un avis juridique. L'applicabilité territoriale doit être vérifiée selon le lieu d'établissement des acteurs et les personnes concernées.

## 2. Checklist AI Act

| Obligation | Comment le projet y répond | Preuve et état |
|---|---|---|
| Gestion des risques (art. 9) | Des analyses de sécurité, d'équité, de robustesse et des limites du modèle ont été réalisées. Elles constituent une première démarche de gestion des risques, mais pas un système complet et documenté de gestion continue. | `reports/fairness_baseline.txt`, `reports/fairness_mitigated.txt`, rapports Trivy et ModelScan — Partiel |
| Données et gouvernance des données (art. 10) | Le jeu German Credit est documenté. Les attributs sensibles age, personal_status et foreign_worker sont étudiés. Les biais potentiels et les petits effectifs de certains groupes sont signalés. | `dataset.yaml`, rapports Fairlearn — Partiel |
| Documentation technique (art. 11) | Une Model Card décrit le modèle, sa finalité, ses métriques, ses limites et ses risques. Les métadonnées de version et l'export ONNX sont disponibles. | `model-card/model-card.md`, `packaging/model/metadata.json` — Partiel |
| Journalisation (art. 12) | Le projet utilise des composants de traçabilité MLOps et des outils de monitoring. La conservation complète de journaux d'événements permettant de satisfaire toutes les exigences réglementaires n'est pas démontrée. | MLflow, configuration de monitoring — À compléter |
| Transparence (art. 13) | Les explications SHAP globales et locales aident à comprendre les facteurs associés aux prédictions. Une Model Card décrit les usages prévus et les limites. Une information adaptée aux personnes concernées reste à mettre en place. | `reports/shap_importance.json`, `reports/explanations_local.md`, `model-card/model-card.md` — Partiel |
| Contrôle humain (art. 14) | Aucune procédure opérationnelle garantissant une intervention humaine compétente avant une décision de crédit n'est démontrée par le laboratoire. | Procédure métier à définir — Non démontré |
| Exactitude, robustesse et cybersécurité (art. 15) | Le modèle est évalué avec plusieurs métriques. L'image Distroless, Trivy, ModelScan, les permissions RBAC minimales et External Secrets Operator renforcent la sécurité technique. | `reports/metrics.json`, rapports Trivy et ModelScan, `k8s/rbac-scoring.yaml`, `k8s/mlflow-creds-source.yaml` — Partiel |

## 3. Preuves produites

### Sécurité de la chaîne logicielle

- `reports/trivy_full.txt` : résultats du scan de l'image initiale.
- `reports/trivy_critical.txt` : synthèse des vulnérabilités critiques.
- `reports/trivy_distroless.txt` : résultats du scan de l'image durcie.
- `reports/modelscan_pickle.txt` : détection de problèmes critiques dans les fichiers pickle de démonstration.
- `reports/modelscan_onnx.txt` : résultat ModelScan sur ONNX. L'absence de problèmes signalés ne constitue pas une garantie de sécurité lorsque le format n'est pas pris en charge.
- `packaging/Dockerfile.distroless` : construction d'une image durcie, exécutée sans privilèges root et sans shell.

### Équité et explicabilité

- `reports/fairness_baseline.txt` et `reports/fairness_baseline.json` : mesures initiales d'équité par groupes.
- `reports/fairness_mitigated.txt` et `reports/fairness_mitigated.json` : comparaison des stratégies de mitigation.
- `reports/shap_importance.json` : importance globale des variables.
- `reports/shap_summary_bar.png` et `reports/shap_beeswarm.png` : visualisations globales SHAP.
- `reports/explanations_local.md` et les fichiers `reports/shap_waterfall_*.png` : explications de trois prédictions individuelles.

### Documentation du modèle

- `model-card/model-card.md` : documentation du modèle et de ses limites.
- `packaging/model/metadata.json` : version 11, alias champion, seuil de décision, caractéristiques et empreinte SHA-256 de l'export ONNX.
- `reports/metrics.json` : métriques d'évaluation du modèle.

### Sécurité Kubernetes et gestion des secrets

- `k8s/rbac-scoring.yaml` : ServiceAccount dédié et permissions minimales pour lire le secret autorisé.
- `k8s/mlflow-creds-source.yaml` : configuration du SecretStore et de l'ExternalSecret.
- Le Secret `s3-credentials` du namespace `scoring` est synchronisé depuis `storage`.
- Les deux clés ont été comparées par empreinte SHA-256 sans afficher leur contenu.
- La suppression du Secret cible a été suivie de sa recréation automatique par External Secrets Operator.

Ces éléments constituent des preuves techniques du laboratoire. Ils ne démontrent pas, à eux seuls, une conformité réglementaire complète.

## 4. Écarts identifiés

1. **Contrôle humain :** aucune procédure métier documentée ne garantit qu'une personne compétente puisse examiner, modifier ou contester une recommandation avant une décision ayant un effet significatif.

2. **Équité :** les mesures Fairlearn montrent des différences entre groupes. Pour `foreign_worker`, le ratio de sélection est d'environ 0,57 et la différence démographique d'environ 0,25. Pour `personal_status`, le ratio est d'environ 0,59. Ces écarts nécessitent une investigation approfondie.

3. **Effectifs limités :** certains groupes ont de très petits effectifs, notamment 6 observations pour `foreign_worker = no` et 9 pour un groupe `personal_status`. Les estimations correspondantes sont donc incertaines.

4. **Variables sensibles et proxies :** retirer une variable sensible ne garantit pas la disparition des biais. Les expériences montrent que d'autres variables peuvent conserver une information indirecte sur les groupes.

5. **Compromis entre équité et performance :** certaines stratégies de mitigation réduisent des écarts mais augmentent fortement le coût métier. Aucune stratégie n'est validée pour un usage réel.

6. **Traçabilité réglementaire :** les preuves disponibles ne démontrent pas une politique complète de conservation, d'accès, d'intégrité et d'archivage des journaux conforme aux exigences applicables.

7. **Gouvernance organisationnelle :** aucun comité d'éthique, responsable réglementaire, processus d'audit indépendant ou dispositif formel de gestion des incidents n'est documenté.

8. **Évaluation des impacts :** aucune analyse d'impact complète sur la protection des données (DPIA/AIPD) ni évaluation formelle des impacts sur les droits fondamentaux n'est fournie.

9. **Données :** le jeu German Credit est ancien et limité. Sa représentativité pour une population actuelle ou un autre pays n'est pas démontrée.

10. **Sécurité :** les scans réalisés identifient encore des vulnérabilités non critiques. Les résultats doivent être suivis et les dépendances mises à jour.

## 5. Recommandations

Avant tout usage réel de scoring de crédit :

1. Mettre en place un système formel de gestion des risques couvrant tout le cycle de vie du modèle.
2. Réaliser une analyse d'impact relative à la protection des données (AIPD/DPIA), lorsque requise par l'article 35 du RGPD.
3. Évaluer les obligations d'analyse d'impact sur les droits fondamentaux prévues par l'article 27 de l'AI Act lorsque ses conditions sont remplies.
4. Organiser une supervision humaine effective : examiner les recommandations, pouvoir les corriger et permettre aux personnes concernées de demander un réexamen.
5. Définir des seuils d'acceptabilité des écarts d'équité et réaliser des audits réguliers sur des données représentatives.
6. Documenter les données, leur provenance, leur qualité, leurs limites et les éventuels biais historiques.
7. Mettre en place une journalisation complète, une politique de conservation et des contrôles d'accès adaptés.
8. Renforcer la documentation technique, les tests de robustesse, la cybersécurité et le suivi des performances après déploiement.
9. Définir les responsabilités du fournisseur et du déployeur, les procédures de gestion des incidents et les modalités d'information des personnes concernées.
10. Vérifier les obligations d'enregistrement et les exigences réglementaires applicables avant toute mise sur le marché ou mise en service.

Le RGPD, notamment son article 22, doit également être examiné lorsqu'une décision individuelle est fondée exclusivement sur un traitement automatisé et produit des effets juridiques ou affecte significativement une personne. Les exceptions prévues par cet article sont encadrées et impliquent des garanties appropriées, dont l'intervention humaine dans les cas prévus.

## Sources

1. **Règlement (UE) 2024/1689 — AI Act**, notamment articles 6, 9 à 15, 27 et annexe III, point 5(b) :
   https://eur-lex.europa.eu/eli/reg/2024/1689/oj

2. **Règlement (UE) 2026/1744 — Digital Omnibus on AI**, modification des échéances d'application :
   https://eur-lex.europa.eu/eli/reg/2026/1744/oj

3. **Règlement (UE) 2016/679 — RGPD**, notamment articles 22 et 35 :
   https://eur-lex.europa.eu/eli/reg/2016/679/oj

4. **CJUE, affaire C-634/21, SCHUFA Holding**, sur l'évaluation automatisée de la solvabilité et l'article 22 du RGPD :
   https://curia.europa.eu/juris/liste.jsf?num=C-634/21

5. **UCI Machine Learning Repository — Statlog (German Credit Data)**, source du jeu de données :
   https://archive.ics.uci.edu/dataset/144/statlog+german+credit+data
