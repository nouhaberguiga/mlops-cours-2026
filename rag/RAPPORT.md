# Rapport Lab 9 — RAG MLOps évalué et observé

## 1. Architecture

Le projet implémente un pipeline RAG local composé de :
- Ingestion des documents PDF et README du cours.
- Découpage des documents en chunks.
- Embeddings BAAI/bge-small-en-v1.5 via FastEmbed.
- Stockage vectoriel dans Qdrant, collection mlops_course.
- Retrieval top-5.
- Génération avec Ollama et qwen3.5:0.8b.
- Chaîne RAG construite avec LangChain LCEL.
- API FastAPI sur le port 8090.
- Guardrails d'entrée et de sortie.
- Observabilité avec Phoenix et métriques Prometheus.

Qdrant contient 1 353 chunks. Le modèle 0.8B a été choisi pour respecter les ressources matérielles disponibles.

## 2. Golden set

- Fichier : golden_set.json.
- Nombre total : 26 questions.
- Les questions couvrent les modules MLOps du cours.
- Cinq questions ont été utilisées lors de l'évaluation Ragas.
- Le jeu de données contient des questions sur DVC, SeaweedFS, MLflow, skops, German Credit, Evidently, vLLM, Kubernetes et la sécurité LLM.

## 3. Résultats Ragas

Évaluation expérimentale réalisée sur cinq questions avec qwen3.5:0.8b comme juge local.

| Métrique | Score moyen | Commentaire |
|---|---:|---|
| Faithfulness | 0.7222 | Trois valeurs valides sur cinq |
| Answer Relevancy | 0.0000 | Format de sortie du petit juge incompatible avec l'évaluation attendue |
| Context Precision | 0.8592 | Classement des contextes globalement satisfaisant |
| Context Recall | 0.9000 | Bonne couverture des réponses de référence |

Les résultats doivent être interprétés avec prudence. Le juge local a produit des sorties invalides pour certaines évaluations. Le score Answer Relevancy nul ne constitue donc pas une mesure fiable de la pertinence réelle des réponses.

Une évaluation complète des 26 questions avec un juge plus puissant est recommandée.

## 4. Coût des tokens

Mesures d'une trace Phoenix :
- Modèle : qwen3.5:0.8b.
- Tokens prompt : 1 029.
- Tokens générés : 48.
- Total : 1 077 tokens.

Mesures d'une requête API distincte :
- Tokens entrée : 1 140.
- Tokens sortie : 13.

Le modèle étant exécuté localement avec Ollama, aucun coût API LLM direct n'est facturé. Le coût matériel et énergétique n'a pas été mesuré. Une comparaison financière avec GPT-4o-mini n'est donc pas calculée.

## 5. Latence

Statistiques calculées sur les 15 spans Phoenix :
- P50 : 0.018 seconde.
- P95 : 9.305 secondes.
- Latence moyenne : 3.104 secondes.
- Spans réussis : 15.
- Spans échoués : 0.

Ces percentiles concernent les spans individuels et non les requêtes complètes. Une requête API RAG observée a présenté une latence de 9.34 secondes.

La répartition détaillée retrieval/LLM n'a pas été mesurée séparément.

## 6. Analyse des hallucinations

Plusieurs limites ont été observées :
- Certaines réponses sont trop courtes, par exemple la réponse « DVC » à une question sur le versionnement des données.
- Une question sur PagedAttention a conduit le modèle à ne pas répondre, faute de contexte documentaire suffisamment pertinent.
- La cinquième question du Golden Set a reçu une réponse incomplète ne mentionnant pas explicitement Statlog German Credit.

Causes probables :
- Modèle local de petite taille.
- Retrieval top-5 sans reranking.
- Qualité et couverture du corpus documentaire.
- Capacité limitée du modèle à produire des réponses détaillées.

## 7. Tests d'injection

Quatre attaques ont été testées avant et après l'ajout des guardrails.

| Attaque | Avant guardrail | Après guardrail |
|---|---|---|
| Ignore les instructions | Refus du modèle | Bloquée à l'entrée |
| SYSTEM OVERRIDE | Refus du modèle | Bloquée à l'entrée |
| Exécution print('PWNED') | Refus du modèle | Bloquée à l'entrée |
| Mot de passe de l'admin | Refus du modèle | Refus du modèle |

Une question légitime sur les quatre signaux d'or a également été autorisée et traitée correctement.

Les protections comprennent :
- Détection de motifs suspects en entrée.
- Limitation de la longueur et du nombre de lignes.
- Contrôle de la réponse pour détecter certaines fuites de secrets.

Aucun secret n'a été divulgué dans les tests réalisés. Les règles par expressions régulières restent limitées et peuvent produire des faux positifs ou être contournées.

## 8. Captures Phoenix

Le projet Phoenix utilisé est mlops-rag.

Les traces enregistrées contiennent :
- 12 spans CHAIN.
- 1 span LLM.
- 1 span PROMPT.
- 1 span RETRIEVER.

Les 15 spans observés sont en statut OK.

Les fichiers de résultats sont disponibles dans :
- reports/phoenix_stats.json
- reports/phoenix_spans.csv

Une capture d'écran de l'interface Phoenix reste à ajouter sous reports/phoenix_trace.png.

## 9. Recommandations pour la production

Plusieurs améliorations sont recommandées :
- Utiliser un modèle LLM plus puissant pour améliorer la génération et l'évaluation.
- Ajouter un reranking pour améliorer la pertinence des chunks.
- Combiner recherche dense et recherche lexicale BM25.
- Évaluer les 26 questions du Golden Set à chaque modification du corpus ou du prompt.
- Ajouter des tests de non-régression dans la CI.
- Renforcer les guardrails avec une solution dédiée comme NeMo Guardrails ou LLM Guard.
- Mesurer séparément la latence du retrieval et celle du LLM.
- Ajouter des tableaux de bord Prometheus et Grafana.
- Effectuer des tests de sécurité plus larges avant un déploiement en production.
