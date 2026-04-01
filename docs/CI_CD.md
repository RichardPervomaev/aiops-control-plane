# CI/CD

## Gates
- Python lint is blocking
- Unit tests run on push and pull_request
- Helm template/lint validation
- Security scan via Trivy

## Image versioning
Images should be tagged with git SHA and semver-compatible release tags instead of only `latest`.
