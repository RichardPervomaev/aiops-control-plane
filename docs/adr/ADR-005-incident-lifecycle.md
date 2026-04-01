# ADR-005: Incident lifecycle

## Status
Accepted

## Lifecycle
Incidents move through the following states:

- open
- mitigated
- resolved
- closed

## Rules
- A newly ingested incident starts as `open`
- Successful autonomous remediation changes state to `mitigated`
- A human or automated validator may set `resolved`
- A resolved incident can be set to `closed` after retention/audit checks

## Persistence
Incident state is persisted through the AIOps state store under /var/lib/aiops.

## API expectation
Portal state must expose incidents together with lifecycle status.
