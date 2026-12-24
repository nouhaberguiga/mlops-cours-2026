"""Publish drift detection results from a JSON report to Prometheus Pushgateway."""

import argparse
import json
from pathlib import Path

from prometheus_client import CollectorRegistry, Gauge, push_to_gateway


def publish_metrics(
    report_path: Path,
    pushgateway_url: str,
    model: str,
) -> None:
    with report_path.open(encoding="utf-8") as file:
        report = json.load(file)

    registry = CollectorRegistry()

    drift_score = Gauge(
        "ml_drift_score",
        "Population Stability Index (PSI) by feature",
        ["feature"],
        registry=registry,
    )

    drift_detected = Gauge(
        "ml_drift_detected",
        "Whether drift was detected for a feature (1=yes, 0=no)",
        ["feature"],
        registry=registry,
    )

    current_rows = Gauge(
        "ml_drift_current_rows",
        "Number of current rows analyzed by drift detection",
        registry=registry,
    )

    for column in report["columns"]:
        feature = column["column"]
        psi = column.get("psi")

        if psi is not None:
            drift_score.labels(feature=feature).set(float(psi))

        drift_detected.labels(feature=feature).set(
            1 if column.get("drift", False) else 0
        )

    current_rows.set(int(report["rows"]["current"]))

    push_to_gateway(
        pushgateway_url,
        job="scoring-drift",
        grouping_key={"model": model},
        registry=registry,
    )

    print(f"Rapport publié : {report_path}")
    print(f"Modèle : {model}")
    print(f"Colonnes analysées : {report['n_columns']}")
    print(f"Colonnes en drift : {report['n_drifted']}")
    print(f"Pushgateway : {pushgateway_url}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Publish drift metrics to Prometheus Pushgateway."
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("reports/drift.json"),
    )
    parser.add_argument(
        "--pushgateway",
        default="http://localhost:19091",
    )
    parser.add_argument(
        "--model",
        default="scoring-model",
    )
    args = parser.parse_args()

    publish_metrics(args.report, args.pushgateway, args.model)


if __name__ == "__main__":
    main()
