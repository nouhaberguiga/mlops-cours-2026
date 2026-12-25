"""Extraction des statistiques d'observabilité depuis Phoenix."""

import json
from pathlib import Path

import pandas as pd
from phoenix.client import Client

PROJECT = "mlops-rag"
PHOENIX_URL = "http://localhost:6006"
REPORTS_DIR = Path("reports")


def main():
    REPORTS_DIR.mkdir(exist_ok=True)

    client = Client(base_url=PHOENIX_URL)
    df = client.spans.get_spans_dataframe(
        project_identifier=PROJECT,
        limit=1000,
    )

    if df.empty:
        print("Aucune trace trouvée dans Phoenix.")
        return

    # Calcul de la durée de chaque opération.
    df["duration_seconds"] = (
        pd.to_datetime(df["end_time"], utc=True)
        - pd.to_datetime(df["start_time"], utc=True)
    ).dt.total_seconds()

    llm = df[df["span_kind"] == "LLM"].copy()

    def token_sum(column):
        if column not in llm.columns:
            return 0
        return int(pd.to_numeric(llm[column], errors="coerce").fillna(0).sum())

    stats = {
        "project": PROJECT,
        "total_spans": int(len(df)),
        "span_types": {
            str(k): int(v)
            for k, v in df["span_kind"].value_counts().items()
        },
        "successful_spans": int((df["status_code"] == "OK").sum()),
        "failed_spans": int((df["status_code"] == "ERROR").sum()),
        "average_span_latency_seconds": round(
            float(df["duration_seconds"].mean()), 3
        ),
        "llm_calls": int(len(llm)),
        "llm_models": sorted(
            llm["attributes.llm.model_name"].dropna().unique().tolist()
        ),
        "prompt_tokens": token_sum("attributes.llm.token_count.prompt"),
        "completion_tokens": token_sum(
            "attributes.llm.token_count.completion"
        ),
        "total_tokens": token_sum("attributes.llm.token_count.total"),
    }

    json_path = REPORTS_DIR / "phoenix_stats.json"
    csv_path = REPORTS_DIR / "phoenix_spans.csv"

    json_path.write_text(
        json.dumps(stats, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )
    df.to_csv(csv_path, index=False)

    print("\n===== PHOENIX OBSERVABILITY REPORT =====")
    for key, value in stats.items():
        print(f"{key}: {value}")

    print(f"\nRapport JSON : {json_path}")
    print(f"Export CSV   : {csv_path}")


if __name__ == "__main__":
    main()
