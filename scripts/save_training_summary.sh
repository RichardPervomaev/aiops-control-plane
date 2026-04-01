#!/usr/bin/env bash
set -euo pipefail

cd /home/mluser/ml-platform

python - <<'PY'
import json
from pathlib import Path
from datetime import datetime

base = Path("/home/mluser/ml-platform")
metrics_path = base / "aiops" / "training" / "retrained" / "metrics.json"
summary_path = base / "aiops" / "reporting" / "training_run_summary.json"

metrics = {}
if metrics_path.exists():
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))

summary = {
    "generated_at": datetime.utcnow().isoformat() + "Z",
    "model_name": "incident_severity_onnx",
    "artifact_paths": {
        "onnx": str(base / "aiops" / "training" / "incident_severity_model.onnx"),
        "joblib": str(base / "aiops" / "training" / "retrained" / "incident_severity_model.joblib"),
        "label_encoder": str(base / "aiops" / "training" / "retrained" / "incident_severity_label_encoder.joblib"),
        "metrics": str(metrics_path),
    },
    "metrics": metrics,
}
summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(summary_path)
PY
