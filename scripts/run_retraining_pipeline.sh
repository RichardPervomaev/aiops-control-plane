#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="${1:-dev}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

export PYTHONPATH="${ROOT_DIR}"
export MLFLOW_TRACKING_URI="${MLFLOW_TRACKING_URI:-file://${ROOT_DIR}/mlflow_artifacts}"

mkdir -p "${ROOT_DIR}/mlflow_artifacts"

echo "== Build retraining dataset =="
# если у тебя есть отдельный builder-скрипт — он вызовется
if [ -f "${ROOT_DIR}/aiops/training/build_retraining_dataset.py" ]; then
  python "${ROOT_DIR}/aiops/training/build_retraining_dataset.py"
else
  echo "Skip dataset builder: ${ROOT_DIR}/aiops/training/build_retraining_dataset.py not found"
fi

echo "== Retrain model =="
python "${ROOT_DIR}/aiops/training/retrain_incident_severity.py"

echo "== Promote retrained model =="
python "${ROOT_DIR}/aiops/training/promote_retrained_model.py"

echo "== Pipeline completed for env: ${ENV_NAME} =="
