import asyncio
import csv
import json
import os
from pathlib import Path

from ragas.metrics.collections import (
    Faithfulness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
)
from ragas.embeddings import BaseRagasEmbedding

from config import get_embeddings, get_judge_llm, REPORTS_DIR
from rag import qa




class FastEmbedRagas(BaseRagasEmbedding):
    """Adaptateur FastEmbed pour les métriques modernes de Ragas."""

    def __init__(self):
        super().__init__()
        self.model = get_embeddings()

    def embed_text(self, text, **kwargs):
        return self.model.embed_query(text)

    async def aembed_text(self, text, **kwargs):
        return await asyncio.to_thread(self.embed_text, text)


LIMIT = int(os.getenv("RAGAS_LIMIT", "5"))


async def evaluate():
    golden_path = Path(__file__).parent / "golden_set.json"

    with open(golden_path, encoding="utf-8") as file:
        golden_set = json.load(file)

    questions = golden_set[:LIMIT]

    judge = get_judge_llm()
    embeddings = FastEmbedRagas()

    metrics = {
        "faithfulness": Faithfulness(llm=judge),
        "answer_relevancy": AnswerRelevancy(
            llm=judge,
            embeddings=embeddings,
        ),
        "context_precision": ContextPrecision(llm=judge),
        "context_recall": ContextRecall(llm=judge),
    }

    results = []

    for index, item in enumerate(questions, start=1):
        question = item["question"]
        reference = item["ground_truth"]

        print(f"\n[{index}/{len(questions)}] {question}", flush=True)

        rag_result = qa.invoke({"query": question})
        answer = rag_result["result"]

        contexts = [
            doc.page_content
            for doc in rag_result["source_documents"]
        ]

        row = {
            "question": question,
            "answer": answer,
            "ground_truth": reference,
            "context_count": len(contexts),
        }

        for name, metric in metrics.items():
            try:
                if name == "faithfulness":
                    score = await metric.ascore(
                        user_input=question,
                        response=answer,
                        retrieved_contexts=contexts,
                    )

                elif name == "answer_relevancy":
                    score = await metric.ascore(
                        user_input=question,
                        response=answer,
                    )

                elif name == "context_precision":
                    score = await metric.ascore(
                        user_input=question,
                        reference=reference,
                        retrieved_contexts=contexts,
                    )

                else:
                    score = await metric.ascore(
                        user_input=question,
                        retrieved_contexts=contexts,
                        reference=reference,
                    )

                row[name] = score.value
                print(f"  {name}: {score.value:.4f}", flush=True)

            except Exception as error:
                row[name] = ""
                print(f"  ERREUR {name}: {error}", flush=True)

        results.append(row)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = REPORTS_DIR / "ragas_results.csv"

    fieldnames = [
        "question",
        "answer",
        "ground_truth",
        "context_count",
        "faithfulness",
        "answer_relevancy",
        "context_precision",
        "context_recall",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nÉvaluation terminée : {output_path}")

    print("\n=== Moyennes Ragas ===")
    for name in metrics:
        scores = [
            float(row[name])
            for row in results
            if row.get(name) != ""
        ]
        if scores:
            print(f"{name}: {sum(scores) / len(scores):.4f}")


if __name__ == "__main__":
    asyncio.run(evaluate())
