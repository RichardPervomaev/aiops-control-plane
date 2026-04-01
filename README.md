# AIOps Control Plane for Kubernetes Incidents

An end-to-end AIOps control plane for Kubernetes workloads.

This project ingests alerts and service signals, scores incidents with an ML model served by Triton, falls back to heuristics when needed, triggers autonomous remediation, validates the outcome, stores audit history, and exposes an operator portal for live incident visibility.

---

## Why this project exists

Most ML projects stop at training and prediction.

This project focuses on what happens around the model in production:

- how incidents are detected
- how they are scored online
- how remediation is triggered
- how outcomes are validated
- how state and audit history are persisted
- how operators see the system in one place

It is closer to an operational control plane than to a standalone model-serving demo.

---

## How this is different from a typical bot

This is **not** a chatbot.

A chatbot waits for a user prompt and returns text.

This system behaves like an autonomous incident-management layer:

- receives alerts from monitoring systems
- normalizes them into incident features
- scores severity with ML plus fallback heuristics
- chooses remediation actions
- executes remediation against a simulated service
- validates whether the situation improved
- persists incident and remediation history
- exposes an operator portal for live operational state

In short:

- a **bot** answers questions
- this **platform** monitors services, scores incidents, triggers remediation, validates outcomes, and keeps operational state

---

## What the platform does

The platform combines:

- **alert ingestion**
- **online incident scoring**
- **autonomous remediation**
- **remediation validation**
- **persistent audit and incident history**
- **operator-facing portal**
- **model retraining and promotion workflow**

It is designed as a portfolio-grade platform project that demonstrates both **ML serving** and **operational systems thinking**.

---

## Core architecture

### Control plane

- **aiops-api**  
  FastAPI runtime for alert ingestion, incident scoring, notification flow, remediation orchestration, and portal state

- **aiops-ui**  
  React + nginx operator portal for KPIs, incidents, remediation history, and system health

- **training / reporting pipeline**  
  Offline retraining, comparison, promotion, and reporting utilities

### Data plane

- **pseudo-prod-service**  
  Simulated production workload with metrics, chaos scenarios, and remediation endpoints

- **pseudo-prod-collector**  
  Metrics-to-incident bridge

- **Triton Inference Server**  
  Online model serving for incident severity prediction

- **Prometheus / Grafana**  
  Observability stack

- **MLflow**  
  Experiment tracking and model iteration support

---

## Main capabilities

- live incident scoring
- Triton-backed online inference
- heuristic fallback when model inference fails
- alert normalization
- autonomous remediation
- remediation validation
- persistent incident state
- remediation audit trail
- operator portal
- retraining and promotion scripts
- ONNX export for Triton serving
- Kubernetes packaging through raw manifests and Helm

---

## Main runtime flow

1. A monitoring system sends an alert.
2. The API normalizes the alert into incident features.
3. The API scores the incident through Triton.
4. If Triton is unavailable or inference parsing fails, heuristic scoring is used.
5. The platform selects a remediation action.
6. The action is executed against the pseudo-production service.
7. Metrics before and after remediation are compared.
8. Incident and remediation history are persisted.
9. The portal shows live state, health, incidents, and remediation results.

---

## Repository structure

```text
api/                 FastAPI control plane runtime
aiops-ui/            React + nginx operator portal
aiops/               shared AIOps logic, training, inference, pseudo-prod, reporting
k8s/                 raw Kubernetes manifests
helm/aiops-platform/ Helm chart
infra/terraform/     Terraform scaffolding
triton/              Triton model repository
mlflow/              MLflow deployment assets
ops/                 runbooks and backup/restore scripts
docs/                architecture, ADRs, SLOs, operations docs
archive/             legacy code moved out of the active project story
```

---

## Services

- **aiops-api** — FastAPI service on port 8000
- **aiops-ui** — nginx-served portal
- **pseudo-prod-service** — service simulator
- **pseudo-prod-collector** — collector bridge
- **ml-triton** — Triton inference server
- **prometheus**
- **grafana**
- **mlflow**

---

## Persistent state

The platform persists operational state under `/var/lib/aiops` through a file-backed state store.

Persisted data includes:

- incident history
- remediation audit history
- portal state summaries

Prometheus and Triton model storage use PVC-backed persistence in Kubernetes.

---

## ML serving contract

The incident severity model uses a fixed shared contract:

- common feature order
- common input dimensionality
- common label order
- ONNX export for Triton

This avoids silent train/serve/runtime mismatches between training, API inference, and model serving.

---

## MLOps loop

The project includes an offline MLOps path for model iteration:

- retraining dataset generation
- model retraining
- metrics comparison
- promotion decision
- ONNX export
- Triton model reload workflow
- MLflow experiment tracking

---

## Kubernetes and packaging

The repository includes:

- raw Kubernetes manifests in `k8s/`
- a Helm chart in `helm/aiops-platform/`
- Terraform scaffolding in `infra/terraform/`

The runtime stack includes:

- API
- UI
- pseudo-production service
- collector
- Triton
- Prometheus
- Grafana
- MLflow

---

## Useful endpoints

### API
- `GET /health`
- `GET /aiops/portal/state`

### Typical local access
- AIOps UI via NodePort or port-forward
- MLflow via port-forward or NodePort
- Grafana via NodePort

---

## Example operational story

This repository is built to demonstrate an operational ML platform, not just a model.

A typical scenario looks like this:

- Prometheus or another monitoring system detects degradation
- the alert is ingested by the API
- the incident is normalized and scored
- Triton serves the online prediction
- the platform may fall back to heuristics if needed
- a remediation action is selected and executed
- the result is validated against updated metrics
- the full event is persisted for audit and portal visibility

This is why the project is positioned as an **AIOps control plane** rather than a simple ML app.

---

## Why this project is useful in a portfolio

This project demonstrates:

- control-plane thinking
- production-oriented ML serving
- remediation feedback loops
- auditability and state persistence
- observability integration
- Kubernetes packaging
- system design beyond a standalone model

It shows how to build the layer **around** an ML model: the layer that makes the model usable in an operational environment.

---

## Current scope

This project is a technical demonstration and portfolio project focused on:

- AIOps platform design
- incident scoring and remediation orchestration
- online ML inference with fallback logic
- observability-driven workflows
- platform packaging and operational storytelling

It is intentionally broader than a training notebook and more operational than a typical ML demo.

---

## Notes

- `archive/` contains legacy code moved out of the active platform story
- the active project line is the AIOps control plane
- Terraform validation may depend on external network access to Terraform provider registries
- MLflow is included for experiment tracking and model iteration support

---

## Summary

This is not “just another ML model” and not “just another bot”.

It is a small but complete operational platform that connects:

- monitoring
- incident feature building
- online ML inference
- remediation logic
- validation
- persistence
- operator visibility

That combination is the main point of the project.
