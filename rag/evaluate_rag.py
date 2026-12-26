import asyncio
import json
import math
import os
import sys

import pandas as pd
from ragas.embeddings.base import BaseRagasEmbedding
from ragas.metrics.collections import (
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    Faithfulness,
)

from config import JUDGE_MODEL, RAG_DIR, REPORTS_DIR, get_embeddings, get_judge_llm
from rag import qa


class RagasEmbeddings(BaseRagasEmbedding):
    def __init__(self, lc_embeddings):
        super().__init__()
        self.lc = lc_embeddings

    def embed_text(self, text: str, **kwargs) -> list[float]:
        return self.lc.embed_query(text)

    async def aembed_text(self, text: str, **kwargs) -> list[float]:
        return self.lc.embed_query(text)


REPORTS_DIR.mkdir(exist_ok=True)
CHECKPOINT = REPORTS_DIR / "ragas_checkpoint.json"
CSV_PATH = REPORTS_DIR / "ragas_results.csv"

golden = json.loads(
    (RAG_DIR / "golden_set.json").read_text(encoding="utf-8")
)

limit = int(os.getenv("RAGAS_LIMIT", "2"))
golden = golden[:limit]

# Charger les résultats précédents pour reprendre sans tout recalculer.
if CHECKPOINT.exists():
    records = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
else:
    records = []

by_question = {r["user_input"]: r for r in records}

metrics = {
    "faithfulness": Faithfulness(llm=get_judge_llm()),
    "answer_relevancy": AnswerRelevancy(
        llm=get_judge_llm(),
        embeddings=RagasEmbeddings(get_embeddings()),
        strictness=1,
    ),
    "context_precision": ContextPrecision(llm=get_judge_llm()),
    "context_recall": ContextRecall(llm=get_judge_llm()),
}

FIELDS = {
    "faithfulness": ("user_input", "response", "retrieved_contexts"),
    "answer_relevancy": ("user_input", "response"),
    "context_precision": ("user_input", "reference", "retrieved_contexts"),
    "context_recall": ("user_input", "retrieved_contexts", "reference"),
}


def save():
    CHECKPOINT.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    pd.DataFrame(records).to_csv(CSV_PATH, index=False)


async def score_all():
    for i, item in enumerate(golden, start=1):
        question = item["question"]

        if question not in by_question:
            print(f"\n[{i}/{len(golden)}] Génération RAG...", flush=True)
            result = qa.invoke({"query": question})

            rec = {
                "user_input": question,
                "response": result["result"],
                "retrieved_contexts": [
                    d.page_content for d in result["source_documents"]
                ],
                "reference": item["ground_truth"],
            }
            records.append(rec)
            by_question[question] = rec
            save()
            print("Réponse RAG sauvegardée.", flush=True)
        else:
            rec = by_question[question]
            print(f"\n[{i}/{len(golden)}] Réponse RAG déjà sauvegardée.", flush=True)

        for name, metric in metrics.items():
            if rec.get(name) is not None:
                print(f"  {name}: déjà calculée, ignorée.", flush=True)
                continue

            print(f"  Calcul de {name}...", flush=True)

            try:
                result = await metric.ascore(
                    **{k: rec[k] for k in FIELDS[name]}
                )
                rec[name] = float(result.value)
            except Exception as e:
                print(f"  Échec {name}: {type(e).__name__}: {e}", flush=True)
                rec[name] = None

            save()
            print(f"  {name}: {rec[name]}", flush=True)

        print(f"Question {i}/{len(golden)} terminée.", flush=True)


print(
    f"\nJuge : {JUDGE_MODEL} — {len(golden)} questions × 4 métriques",
    flush=True,
)

asyncio.run(score_all())

df = pd.DataFrame([by_question[x["question"]] for x in golden])
summary = {}

for name in metrics:
    values = pd.to_numeric(df[name], errors="coerce")
    summary[name] = (
        round(float(values.mean()), 3) if values.notna().any() else None
    )

save()

print("\n=== RESULTATS RAGAS ===", flush=True)
print(summary, flush=True)

(REPORTS_DIR / "ragas_summary.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8",
)

threshold = os.getenv("RAGAS_MIN_FAITHFULNESS")
if threshold and (
    summary["faithfulness"] is None
    or summary["faithfulness"] < float(threshold)
):
    print(f"ECHEC : faithfulness < {threshold}", flush=True)
    sys.exit(1)

print(f"\nRésultats sauvegardés dans {REPORTS_DIR}", flush=True)
