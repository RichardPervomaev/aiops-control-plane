from __future__ import annotations

from typing import Any, Dict, List, Mapping

from aiops.contracts.model_contract import (
    FAULT_TYPE_ORDER,
    FEATURE_NAMES,
    LABEL_ORDER,
    MODEL_INPUT_DIM,
    NUMERIC_FEATURE_NAMES,
    TARGET_SERVICE_ORDER,
    fault_type_to_one_hot,
    target_service_to_one_hot,
)


def build_feature_vector(payload: Mapping[str, Any] | Dict[str, Any]) -> List[float]:
    numeric_features = [
        float(payload.get("critical_service_flag", 0)),
        float(payload.get("affected_services_count", 0)),
        float(payload.get("latency_p95_delta", 0.0)),
        float(payload.get("error_rate_delta", 0.0)),
        float(payload.get("restart_count", 0)),
        float(payload.get("cpu_usage_delta", 0.0)),
        float(payload.get("memory_usage_delta", 0.0)),
        float(payload.get("alert_count", 0)),
        float(payload.get("log_anomaly_score", 0.0)),
        float(payload.get("k8s_event_count", 0)),
    ]

    vector = (
        fault_type_to_one_hot(str(payload.get("fault_type", "unknown")))
        + target_service_to_one_hot(str(payload.get("target_service", "unknown")))
        + numeric_features
    )

    if len(vector) != MODEL_INPUT_DIM:
        raise ValueError(f"Feature vector size must be {MODEL_INPUT_DIM}, got {len(vector)}")

    return vector
