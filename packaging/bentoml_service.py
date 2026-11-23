import json
from pathlib import Path

import bentoml
import numpy as np
import onnxruntime as ort


ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "packaging/model/model.onnx"
METADATA_PATH = ROOT / "packaging/model/metadata.json"


@bentoml.service(
    name="credit_scoring_service",
    resources={"cpu": "1"},
)
class CreditScoringService:

    def __init__(self):
        self.metadata = json.loads(METADATA_PATH.read_text())
        self.numeric = self.metadata["features"]["numeric"]
        self.categorical = self.metadata["features"]["categorical"]
        self.threshold = self.metadata["threshold"]

        self.session = ort.InferenceSession(
            str(MODEL_PATH),
            providers=["CPUExecutionProvider"],
        )

    @bentoml.api
    def predict(self, records: list[dict]) -> list[dict]:
        numeric_data = {
            name: np.array(
                [[float(row[name])] for row in records],
                dtype=np.float64,
            )
            for name in self.numeric
        }

        categorical_data = {
            name: np.array(
                [[str(row[name])] for row in records],
                dtype=object,
            )
            for name in self.categorical
        }

        inputs = {**numeric_data, **categorical_data}
        outputs = self.session.run(None, inputs)

        probabilities = np.asarray(outputs[1])
        bad_probabilities = probabilities[:, 1]

        return [
            {
                "probability_bad": round(float(probability), 6),
                "decision": (
                    "bad" if probability >= self.threshold else "good"
                ),
            }
            for probability in bad_probabilities
        ]
