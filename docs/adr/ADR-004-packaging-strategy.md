# ADR-004: Packaging Strategy

## Status
Accepted

## Decision
Use:
- raw Kubernetes manifests as fallback/debug path
- Helm as active packaging layer
- Terraform as infra/deployment orchestration scaffold
- Makefile as local operator entrypoint

## Rationale
This keeps the working demo intact while adding production-grade packaging structure.

## Current Limitation
Terraform provider bootstrap is currently blocked in this environment due regional access restrictions to HashiCorp registry.
Therefore Helm + raw manifests remain the active deployment path on this workstation.
