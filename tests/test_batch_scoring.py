"""Tests de l'extension batch-scoring, sans MLflow, S3 ni Kubernetes."""

import numpy as np
import onnxruntime as ort
import pytest

from batch_scoring.run import (
    convert_csv_row,
    make_validator,
    score_rows,
)


def test_batch_identique_api(api, contract, mini_model, make_frame):
    """Les probabilités batch doivent être identiques à celles de /predict."""
    frame = make_frame(contract, n=8, seed=42)
    rows = frame[contract.features].to_dict(orient="records")

    session = ort.InferenceSession(
        str(mini_model),
        providers=["CPUExecutionProvider"],
    )
    batch_probabilities = score_rows(rows, session, contract)

    response = api.post("/predict", json={"instances": rows})
    assert response.status_code == 200

    api_results = response.json()["predictions"]
    api_probabilities = np.array([item["probability"] for item in api_results])
    api_predictions = np.array([item["prediction"] for item in api_results])

    np.testing.assert_allclose(
        batch_probabilities,
        api_probabilities,
        rtol=1e-6,
        atol=1e-7,
    )

    batch_predictions = (batch_probabilities >= response.json()["threshold"]).astype(int)
    np.testing.assert_array_equal(batch_predictions, api_predictions)


def test_validation_accepte_une_ligne_valide(contract, make_frame):
    frame = make_frame(contract, n=1, seed=42)
    raw = frame[contract.features].iloc[0].to_dict()

    converted = convert_csv_row(raw, contract)
    validator = make_validator(contract)
    validated = validator.model_validate(converted)

    assert set(validated.model_dump()) == set(contract.features)


def test_validation_rejette_un_type_invalide(contract, make_frame):
    frame = make_frame(contract, n=1, seed=42)
    raw = frame[contract.features].iloc[0].to_dict()

    numeric_column = contract.numeric[0]
    raw[numeric_column] = "pas-un-nombre"

    with pytest.raises(ValueError):
        converted = convert_csv_row(raw, contract)
        make_validator(contract).model_validate(converted)


def test_validation_rejette_une_colonne_inconnue(contract, make_frame):
    frame = make_frame(contract, n=1, seed=42)
    raw = frame[contract.features].iloc[0].to_dict()
    raw["colonne_inconnue"] = 123

    with pytest.raises(ValueError):
        make_validator(contract).model_validate(raw)



def test_isolation_lignes_invalides(contract, make_frame):
    frame = make_frame(contract, n=4, seed=42)
    validator = make_validator(contract)

    rows = frame[contract.features].to_dict(orient="records")
    rows[1][contract.numeric[0]] = "pas-un-nombre"

    valid = []
    rejected = []

    for index, raw in enumerate(rows, start=2):
        try:
            converted = convert_csv_row(raw, contract)
            valid.append(validator.model_validate(converted))
        except (ValueError, Exception) as exc:
            rejected.append({"row_number": index, "error": str(exc)})

    assert len(valid) == 3
    assert len(rejected) == 1
    assert len(valid) + len(rejected) == len(rows)
    assert rejected[0]["row_number"] == 3


def test_run_csv_par_morceaux(monkeypatch, tmp_path, contract, make_frame, mini_model):
    import json
    import shutil

    import pandas as pd

    import batch_scoring.run as batch

    frame = make_frame(contract, n=4, seed=42).astype(object)
    frame.loc[1, contract.numeric[0]] = "pas-un-nombre"

    input_file = tmp_path / "input.csv"
    frame[contract.features].to_csv(input_file, index=False)

    output_file = tmp_path / "predictions.csv"
    rejects_file = tmp_path / "rejects.csv"

    metadata_file = mini_model.parent / "metadata.json"
    metadata_file.write_text(json.dumps({
        "model_version": "test",
        "threshold": 0.4,
    }))

    class FakeS3:
        def download_file(self, bucket, key, destination):
            shutil.copyfile(input_file, destination)

        def upload_file(self, source, bucket, key):
            destination = output_file if key == "predictions.csv" else rejects_file
            shutil.copyfile(source, destination)

    # Données synthétiques (modalités a, b, c) : le contrat est testé à part.
    monkeypatch.setattr(batch, "load_rules", lambda columns: [])
    monkeypatch.setattr(batch, "MODEL_PATH", mini_model)
    monkeypatch.setattr(batch, "METADATA_PATH", metadata_file)
    monkeypatch.setattr(batch.boto3, "client", lambda *args, **kwargs: FakeS3())
    monkeypatch.setattr(batch.subprocess, "run", lambda *args, **kwargs: None)

    monkeypatch.setenv("INPUT_S3_URI", "s3://input/data.csv")
    monkeypatch.setenv("OUTPUT_S3_URI", "s3://output/predictions.csv")
    monkeypatch.setenv("REJECTS_S3_URI", "s3://output/rejects.csv")
    monkeypatch.setenv("CHUNK_SIZE", "2")
    monkeypatch.setenv("BATCH_RUN_TIMESTAMP", "2026-12-26T12:00:00+00:00")

    batch.run()

    predictions = pd.read_csv(output_file)
    rejects = pd.read_csv(rejects_file)

    assert len(predictions) == 3
    assert len(rejects) == 1
    assert predictions["row_number"].tolist() == [2, 4, 5]
    assert rejects["row_number"].tolist() == [3]
    assert predictions["model_version"].unique().tolist() == ["test"]
    assert predictions["scored_at"].unique().tolist() == [
        "2026-12-26T12:00:00+00:00"
    ]


@pytest.mark.parametrize(
    ("column", "value"),
    [("credit_amount", -500.0), ("purpose", "abc"), ("age", None)],
)
def test_rejet_hors_contrat(contract, column, value):
    """Une ligne conforme au Lab 3 passe ; une valeur hors contrat la rejette."""
    from batch_scoring.run import check_domain, load_rules

    rules = load_rules(contract.features)
    row = {
        kw["column"]: kw["value_set"][0] if "value_set" in kw else kw["max_value"]
        for _, kw in rules
    }
    assert set(row) == set(contract.features)
    check_domain(row, rules)

    row[column] = value
    with pytest.raises(ValueError, match=column):
        check_domain(row, rules)
