# Model Comparison Report

Generated at: **2026-03-31T02:21:37.650426+00:00**

## Summary

- Decision: **REJECT**
- Baseline tag: **incident_severity_baseline**
- Candidate tag: **incident_severity_retrained_candidate**

## Key Metrics

| Metric | Baseline | Candidate | Delta |
|---|---:|---:|---:|
| accuracy | 0.8580 | 0.8052 | -0.0528 |
| macro_f1 | 0.8200 | 0.7015 | -0.1185 |
| weighted_f1 | 0.8573 | 0.7991 | -0.0582 |
| recall_low | 0.5900 | 0.2414 | -0.3486 |
| f1_low | 0.6900 | 0.3889 | -0.3011 |

## Decision Reasons

- macro_f1 ухудшился: 0.7015 < 0.8200
- weighted_f1 ухудшился: 0.7991 < 0.8573
- accuracy упал сильнее допустимого порога: 0.8052 < 0.8580 - 0.005
- recall по классу 'low' ухудшился: 0.2414 < 0.5900

## Artifact Paths

- Baseline joblib: `/home/mluser/ml-platform/aiops/training/incident_severity_model.joblib`
- Baseline onnx: `/home/mluser/ml-platform/aiops/training/incident_severity_model.onnx`
- Candidate joblib: `/home/mluser/ml-platform/aiops/training/retrained/incident_severity_model.joblib`
- Candidate onnx: `/home/mluser/ml-platform/aiops/training/retrained/incident_severity_model.onnx`

## Artifact Hashes

- Baseline joblib sha256: `86f7ca459426ff98394aed4ed6a53e6a6468857e74e15e0d4524f3b27c6303e4`
- Baseline onnx sha256: `afbdb2288e53f95136e458ff9e52abd8b4c3a2f9b46366d6fa11a188cf292611`
- Candidate joblib sha256: `9e4467a2d3266dcf33ec4b2268aa439e9982b2693314edb60792ba2081f31548`
- Candidate onnx sha256: `c0953c2ffce60fd5b33346b933be9b137163e725841c4c1fbc77bad5739dbbd1`

## Interpretation

Этот отчёт фиксирует, почему candidate-модель была допущена или не допущена к повышению.
Это и есть audit trail ML-процесса: решение принимается не вручную «на глаз», а по правилам.
