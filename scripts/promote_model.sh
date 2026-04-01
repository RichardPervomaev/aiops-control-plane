#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="/home/mluser/ml-platform"
export PYTHONPATH="${ROOT_DIR}"

python "${ROOT_DIR}/aiops/training/promote_retrained_model.py"
