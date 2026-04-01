#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASE_DIR="${PROJECT_ROOT}/aiops/training"
BACKUP_DIR="${BASE_DIR}/backup"
TRITON_RELOAD_SCRIPT="${PROJECT_ROOT}/scripts/reload_incident_severity_model.sh"

ACTIVE_MODEL="${BASE_DIR}/incident_severity_model.joblib"
ACTIVE_ONNX="${BASE_DIR}/incident_severity_model.onnx"
ACTIVE_ENCODER="${BASE_DIR}/incident_severity_label_encoder.joblib"

BACKUP_MODEL="${BACKUP_DIR}/incident_severity_model.joblib"
BACKUP_ONNX="${BACKUP_DIR}/incident_severity_model.onnx"
BACKUP_ENCODER="${BACKUP_DIR}/incident_severity_label_encoder.joblib"

print_step() {
  echo
  echo "============================================================"
  echo "$1"
  echo "============================================================"
}

print_step "Checking backup files"

test -f "${BACKUP_MODEL}"
test -f "${BACKUP_ONNX}"
test -f "${BACKUP_ENCODER}"

print_step "Restoring backup into active artifacts"

cp "${BACKUP_MODEL}" "${ACTIVE_MODEL}"
cp "${BACKUP_ONNX}" "${ACTIVE_ONNX}"
cp "${BACKUP_ENCODER}" "${ACTIVE_ENCODER}"

print_step "Showing hashes after rollback"

sha256sum "${ACTIVE_ONNX}"
sha256sum "${BACKUP_ONNX}"

print_step "Reloading Triton with rolled-back model"

bash "${TRITON_RELOAD_SCRIPT}"

print_step "Rollback complete"

echo "Active model restored from backup."
