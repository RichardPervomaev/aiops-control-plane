import os
from typing import Dict, Any, List

import joblib
import requests

from aiops.inference.feature_builder import build_feature_vector


DEFAULT_TRITON_URL = os.getenv("TRITON_URL", "http://localhost:8000")
MODEL_NAME = "incident_severity_onnx"
LABEL_ENCODER_PATH = "/home/mluser/ml-platform/aiops/training/incident_severity_label_encoder.joblib"


class TritonSeverityClient:
    def __init__(self, triton_url: str = DEFAULT_TRITON_URL):
        self.triton_url = triton_url.rstrip("/")
        self.label_encoder = joblib.load(LABEL_ENCODER_PATH)

    def predict(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        vector: List[float] = build_feature_vector(payload)

        infer_body = {
            "inputs": [
                {
                    "name": "float_input",
                    "shape": [1, 26],
                    "datatype": "FP32",
                    "data": [vector],
                }
            ],
            "outputs": [
                {"name": "label"},
                {"name": "probabilities"},
            ],
        }

        response = requests.post(
            f"{self.triton_url}/v2/models/{MODEL_NAME}/infer",
            json=infer_body,
            timeout=30,
        )
        response.raise_for_status()

        result = response.json()

        outputs = {item["name"]: item for item in result["outputs"]}

        raw_label = int(outputs["label"]["data"][0])
        probabilities = outputs["probabilities"]["data"]

        class_names = list(self.label_encoder.classes_)
        predicted_label = self.label_encoder.inverse_transform([raw_label])[0]

        prob_map = {
            class_names[i]: float(probabilities[i]) for i in range(len(class_names))
        }

        confidence = max(prob_map.values())

        return {
            "severity_id": raw_label,
            "severity_label": predicted_label,
            "confidence": confidence,
            "probabilities": prob_map,
            "model_name": MODEL_NAME,
            "feature_vector": vector,
        }
