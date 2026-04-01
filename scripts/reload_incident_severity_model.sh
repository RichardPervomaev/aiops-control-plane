#!/usr/bin/env bash
set -euo pipefail

MODEL_NAME="incident_severity_onnx"
NAMESPACE="ml-platform"
DEPLOYMENT_NAME="ml-triton"

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE_MODEL_PATH="${PROJECT_ROOT}/aiops/training/incident_severity_model.onnx"
TARGET_MODEL_DIR="${PROJECT_ROOT}/triton/models/incident_severity_onnx/1"
TARGET_MODEL_PATH="${PROJECT_ROOT}/triton/models/incident_severity_onnx/1/model.onnx"
TRITON_MODEL_CONFIG_PATH="${PROJECT_ROOT}/triton/models/incident_severity_onnx/config.pbtxt"

TRITON_HTTP_URL="${TRITON_HTTP_URL:-http://localhost:8000}"
ROLLOUT_TIMEOUT="${ROLLOUT_TIMEOUT:-180s}"
READINESS_RETRIES="${READINESS_RETRIES:-30}"
READINESS_SLEEP_SECONDS="${READINESS_SLEEP_SECONDS:-2}"

print_step() {
  echo
  echo "============================================================"
  echo "$1"
  echo "============================================================"
}

require_file() {
  local path="$1"
  if [[ ! -f "$path" ]]; then
    echo "ERROR: required file not found: $path" >&2
    exit 1
  fi
}

require_command() {
  local cmd="$1"
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "ERROR: required command not found: $cmd" >&2
    exit 1
  fi
}

print_step "Checking required commands"
require_command cp
require_command mkdir
require_command sha256sum
require_command kubectl
require_command curl

print_step "Checking required files"
require_file "$SOURCE_MODEL_PATH"
require_file "$TRITON_MODEL_CONFIG_PATH"

print_step "Ensuring target model directory exists"
mkdir -p "$TARGET_MODEL_DIR"

print_step "Copying ONNX model into Triton repository"
cp "$SOURCE_MODEL_PATH" "$TARGET_MODEL_PATH"

print_step "Verifying source and target hashes"
sha256sum "$SOURCE_MODEL_PATH"
sha256sum "$TARGET_MODEL_PATH"

print_step "Restarting Triton deployment"
kubectl rollout restart deployment/"$DEPLOYMENT_NAME" -n "$NAMESPACE"

print_step "Waiting for Triton rollout to finish"
kubectl rollout status deployment/"$DEPLOYMENT_NAME" -n "$NAMESPACE" --timeout="$ROLLOUT_TIMEOUT"

print_step "Showing Triton pods"
kubectl get pods -n "$NAMESPACE" -l app=ml-triton -o wide || true

print_step "Checking Triton model readiness"
MODEL_URL="${TRITON_HTTP_URL}/v2/models/${MODEL_NAME}"

attempt=1
until curl -fsS "$MODEL_URL"; do
  if (( attempt >= READINESS_RETRIES )); then
    echo
    echo "ERROR: Triton model did not become ready after ${READINESS_RETRIES} attempts." >&2
    echo "Try checking logs with:" >&2
    echo "kubectl logs -f deployment/${DEPLOYMENT_NAME} -n ${NAMESPACE}" >&2
    exit 1
  fi

  echo
  echo "Model endpoint not ready yet. Attempt ${attempt}/${READINESS_RETRIES}. Retrying in ${READINESS_SLEEP_SECONDS}s..."
  sleep "$READINESS_SLEEP_SECONDS"
  attempt=$((attempt + 1))
done

echo
echo "SUCCESS: Model '${MODEL_NAME}' has been reloaded and is reachable at:"
echo "$MODEL_URL"
