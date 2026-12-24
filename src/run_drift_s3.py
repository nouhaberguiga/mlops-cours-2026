"""Detect drift on the newest complete Airflow workspace stored in S3."""

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import boto3


BUCKET = os.environ.get("DRIFT_S3_BUCKET", "airflow-data")
SOURCE_PREFIX = "scoring/"
STATE_KEY = "scoring-drift-state/last_processed.json"
PUSHGATEWAY = os.environ.get(
    "PUSHGATEWAY_URL",
    "http://prometheus-pushgateway.monitoring.svc.cluster.local:9091",
)
MODEL = os.environ.get("DRIFT_MODEL", "scoring-model")


def find_latest_valid_workspace(s3):
    """Return the newest workspace containing both required CSV files."""
    paginator = s3.get_paginator("list_objects_v2")
    workspaces = {}

    for page in paginator.paginate(Bucket=BUCKET, Prefix=SOURCE_PREFIX):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            parts = key.split("/")

            if len(parts) < 4 or parts[0] != "scoring":
                continue

            workspace = "/".join(parts[:2]) + "/"
            relative_key = "/".join(parts[2:])

            info = workspaces.setdefault(
                workspace,
                {"files": set(), "modified": datetime.min.replace(tzinfo=timezone.utc)},
            )

            info["files"].add(relative_key)

            if relative_key in (
                "data/processed/train.csv",
                "data/processed/test.csv",
            ):
                if obj["LastModified"] > info["modified"]:
                    info["modified"] = obj["LastModified"]

    candidates = []

    for workspace, info in workspaces.items():
        required = {
            "data/processed/train.csv",
            "data/processed/test.csv",
        }

        if required.issubset(info["files"]):
            candidates.append((info["modified"], workspace))

    if not candidates:
        return None

    candidates.sort(reverse=True)
    return candidates[0][1]


def read_last_processed(s3):
    try:
        response = s3.get_object(Bucket=BUCKET, Key=STATE_KEY)
        state = json.loads(response["Body"].read().decode("utf-8"))
        return state.get("workspace")
    except s3.exceptions.NoSuchKey:
        return None
    except Exception as exc:
        if getattr(exc, "response", {}).get("Error", {}).get("Code") == "NoSuchKey":
            return None
        raise


def main():
    s3 = boto3.client(
        "s3",
        endpoint_url=os.environ["AWS_ENDPOINT_URL"],
        region_name=os.environ.get("AWS_DEFAULT_REGION", "us-east-1"),
    )

    print("=== Recherche du dernier workspace Airflow valide ===")
    workspace = find_latest_valid_workspace(s3)

    if workspace is None:
        print("Aucun workspace complet contenant train.csv et test.csv.")
        return 0

    print(f"Workspace sélectionné : {workspace}")

    last_processed = read_last_processed(s3)

    if workspace == last_processed:
        print("Aucune nouvelle exécution Airflow. Drift non retraité.")
        return 0

    print("Nouvelle exécution détectée.")

    with tempfile.TemporaryDirectory(prefix="scoring-drift-") as tmp:
        workdir = Path(tmp)
        data_dir = workdir / "data" / "processed"
        reports_dir = workdir / "reports"
        data_dir.mkdir(parents=True)
        reports_dir.mkdir(parents=True)

        (workdir / "params.yaml").write_bytes(
            Path("/app/params.yaml").read_bytes()
        )

        for filename in ("train.csv", "test.csv"):
            key = workspace + "data/processed/" + filename
            destination = data_dir / filename
            print(f"Téléchargement : {key}")
            s3.download_file(BUCKET, key, str(destination))

        env = os.environ.copy()
        env["PYTHONPATH"] = "/app"
        env["DATASET_CONFIG"] = "/app/dataset.yaml"
        env["DO_NOT_TRACK"] = "true"

        print("\n=== Détection du drift ===")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "src.detect_drift",
                str(data_dir / "train.csv"),
                str(data_dir / "test.csv"),
                "--no-fail",
            ],
            cwd=workdir,
            env=env,
            check=True,
        )

        report_path = reports_dir / "drift.json"
        if not report_path.is_file():
            raise RuntimeError("Le rapport reports/drift.json n'a pas été généré.")

        print("\n=== Publication des métriques ===")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "src.push_drift_metrics",
                "--report",
                str(report_path),
                "--pushgateway",
                PUSHGATEWAY,
                "--model",
                MODEL,
            ],
            cwd=workdir,
            env=env,
            check=True,
        )

    state = {
        "workspace": workspace,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "model": MODEL,
    }

    s3.put_object(
        Bucket=BUCKET,
        Key=STATE_KEY,
        Body=(json.dumps(state, indent=2) + "\n").encode("utf-8"),
        ContentType="application/json",
    )

    print(f"\nWorkspace enregistré dans s3://{BUCKET}/{STATE_KEY}")
    print("=== Traitement terminé avec succès ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
