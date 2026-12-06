"""Corps de requête construits depuis dataset.yaml et les lignes réelles de test.csv."""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from src.dataset_config import load_config  # noqa: E402

cfg = load_config(ROOT / "dataset.yaml")


def load_rows(csv: Path = ROOT / "data/processed/test.csv") -> list[dict]:
    """Charge les features et convertit les NaN en None."""
    df = pd.read_csv(csv)[cfg.features]
    return df.astype(object).where(df.notna(), None).to_dict("records")


def complete_rows(rows: list[dict]) -> list[dict]:
    """Écarte les lignes contenant des valeurs numériques manquantes."""
    return [
        row for row in rows
        if all(row[column] is not None for column in cfg.numeric)
    ]


def v1_body(rows: list[dict]) -> dict:
    return {"instances": rows}


def v2_body(rows: list[dict]) -> dict:
    n = len(rows)

    inputs = [
        {
            "name": column,
            "shape": [n, 1],
            "datatype": "FP64",
            "data": [float(row[column]) for row in rows],
        }
        for column in cfg.numeric
    ]

    inputs += [
        {
            "name": column,
            "shape": [n, 1],
            "datatype": "BYTES",
            "data": [row[column] or "" for row in rows],
        }
        for column in cfg.categorical
    ]

    return {"inputs": inputs, "outputs": [{"name": "probabilities"}]}


def v2_positive_proba(response: dict) -> list[float]:
    output = next(
        item for item in response["outputs"]
        if item["name"] == "probabilities"
    )
    return [float(value) for value in output["data"][1::2]]
