# Security Baseline

## Current baseline
- namespace isolation
- dedicated service account scaffold
- role / rolebinding scaffold
- secrets externalized via Kubernetes Secret references
- persistent audit trail

## Next hardening steps
- dedicated service accounts for all components
- least-privilege RBAC
- network policies
- external secret manager
- signed image pipeline
- backup encryption
