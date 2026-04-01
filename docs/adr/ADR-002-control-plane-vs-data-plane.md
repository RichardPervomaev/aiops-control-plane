# ADR-002: Control Plane vs Data Plane

## Status
Proposed

## Control Plane
- aiops-api
- aiops-ui
- policy / routing / audit logic
- Terraform / Helm / CI

## Data Plane
- pseudo-prod-service
- Prometheus signals
- Grafana dashboards
- Triton inference serving
- future synthetic checks

## Goal
Make responsibilities explicit and reduce architectural ambiguity.
