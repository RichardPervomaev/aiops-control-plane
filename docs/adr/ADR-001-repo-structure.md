# ADR-001: Repo structure

## Status
Accepted

## Context
The repository previously mixed an active AIOps control-plane implementation with an older generic ML platform prototype at the repository root, which created architectural ambiguity.

## Decision
The active product line is the AIOps control plane:
- api/
- aiops/
- aiops-ui/
- k8s/
- helm/aiops-platform/
- infra/terraform/
- ops/
- docs/

Legacy generic-ML artifacts are retained only under archive/legacy_generic_ml_platform/ and are not part of the active build, deploy, or portfolio story.

## Consequences
The repository becomes single-story and easier to review.
