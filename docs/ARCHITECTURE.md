# Architecture

## Overview
This platform is split into two major domains:

### Control Plane
Responsible for:
- incident ingestion
- scoring and routing
- remediation policy
- UI and operator workflows
- persistence of incident state
- packaging and deployment discipline

Components:
- `api/`
- `aiops-ui/`
- `helm/`
- `infra/terraform/`
- `docs/`
- `.github/workflows/`

### Data Plane
Responsible for:
- workload simulation
- telemetry generation
- metrics exposure
- online model serving
- synthetic chaos scenarios

Components:
- `aiops/pseudo_prod/`
- `aiops/training/`
- `aiops/reporting/`
- `triton/`
- `mlflow/`

## Incident lifecycle
1. detect
2. normalize
3. score
4. explain
5. remediate
6. validate
7. audit
8. persist
9. close or escalate

## Model lifecycle
1. build retraining dataset
2. retrain severity model
3. export ONNX
4. compare with previous model
5. promote
6. reload Triton
7. serve inference via API

## Persistence
Current baseline:
- PVC-backed file storage for portal/remediation state

Future target:
- Redis/Postgres shared state
- object-storage-backed model artifacts
