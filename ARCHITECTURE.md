# Architecture

## Current major components
- aiops-api
- aiops-ui
- pseudo-prod-service
- pseudo-prod-collector
- Prometheus
- Grafana
- Triton

## Packaging layers
- raw k8s manifests
- Helm chart
- Terraform environment modules
- Makefile
- CI

## Next architecture goals
- strict control plane / data plane split
- multi-environment strategy
- Redis/Postgres-backed shared state
- RBAC and security hardening
