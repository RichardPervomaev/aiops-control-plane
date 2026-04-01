#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_PATH="${BASE_DIR}/.venv/bin/activate"

BUILD_DATASET_SCRIPT="${BASE_DIR}/aiops/training/build_retraining_dataset.py"
RETRAIN_SCRIPT="${BASE_DIR}/aiops/training/retrain_incident_severity.py"
COMPARE_SCRIPT="${BASE_DIR}/aiops/reporting/compare_model_versions.py"
RELOAD_SCRIPT="${BASE_DIR}/scripts/reload_incident_severity_model.sh"

BASELINE_DIR="${BASE_DIR}/aiops/training"
RETRAINED_DIR="${BASELINE_DIR}/retrained"
COMPARISON_JSON="${BASE_DIR}/aiops/reporting/model_comparison.json"
COMPARISON_MD="${BASE_DIR}/aiops/reporting/model_comparison.md"

print_step() {
  echo
  echo "============================================================"
  echo "$1"
  echo "============================================================"
}

require_file() {
  local path="$1"
  if [[ ! -f "$path" ]]; then
    echo "ERROR: Required file not found: $path"
    exit 1
  fi
}

print_step "Activating virtual environment"
source "${VENV_PATH}"

print_step "Checking required scripts"
require_file "${BUILD_DATASET_SCRIPT}"
require_file "${RETRAIN_SCRIPT}"
require_file "${COMPARE_SCRIPT}"
require_file "${RELOAD_SCRIPT}"

print_step "Building retraining dataset"
python "${BUILD_DATASET_SCRIPT}"

print_step "Retraining candidate model"
python "${RETRAIN_SCRIPT}"

print_step "Comparing baseline vs retrained candidate"
python "${COMPARE_SCRIPT}"

print_step "Showing comparison report"
cat "${COMPARISON_MD}"

DECISION=$(
python - <<'PY'
import json
from pathlib import Path

path = Path(__import__("os").environ["BASE_DIR"]) / "aiops" / "reporting" / "model_comparison.json"
data = json.loads(path.read_text(encoding="utf-8"))
print(data["promotion_decision"]["decision"])
PY
)

print_step "Promotion decision"
echo "Decision = ${DECISION}"

if [[ "${DECISION}" != "PROMOTE" ]]; then
  echo "Candidate model was NOT promoted. Active model remains unchanged."
  exit 0
fi

print_step "Promoting retrained artifacts to active baseline"
cp "${RETRAINED_DIR}/incident_severity_model.onnx" "${BASELINE_DIR}/incident_severity_model.onnx"
cp "${RETRAINED_DIR}/incident_severity_model.joblib" "${BASELINE_DIR}/incident_severity_model.joblib"
cp "${RETRAINED_DIR}/incident_severity_label_encoder.joblib" "${BASELINE_DIR}/incident_severity_label_encoder.joblib"
cp "${RETRAINED_DIR}/classification_report.txt" "${BASELINE_DIR}/classification_report.txt"
cp "${RETRAINED_DIR}/metrics.json" "${BASELINE_DIR}/baseline_metrics.json"

print_step "Reloading Triton with promoted model"
bash "${RELOAD_SCRIPT}"

print_step "Done"
echo "Promotion finished successfully."
echo "Active baseline has been updated from retrained candidate."
echo "Comparison JSON: ${COMPARISON_JSON}"
echo "Comparison MD:   ${COMPARISON_MD}"
