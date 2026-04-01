# MLflow Plan

## Goal
Use MLflow as the experiment and model lifecycle layer for the incident severity model.

## Target lifecycle
1. Train model
2. Log run to MLflow
3. Store metrics and artifacts
4. Register model version
5. Export ONNX artifact
6. Promote selected version
7. Load/promote into Triton serving path
8. Observe runtime behavior

## Why it matters
This turns the project from a serving demo into an MLOps-capable platform story.
