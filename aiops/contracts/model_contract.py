from __future__ import annotations

from typing import Dict, List

# -----------------------------------------------------------------------------
# Model metadata
# -----------------------------------------------------------------------------

MODEL_NAME = "incident_severity_onnx"
MODEL_INPUT_NAME = "float_input"
MODEL_INPUT_DATATYPE = "FP32"
MODEL_INPUT_DIM = 26

# Probability / label order must stay aligned with:
# - training export
# - Triton output parsing
# - docs/MODEL_CONTRACT.md
LABEL_ORDER: List[str] = ["critical", "high", "low", "medium"]

SEVERITY_TO_ID: Dict[str, int] = {label: idx for idx, label in enumerate(LABEL_ORDER)}

# -----------------------------------------------------------------------------
# Feature domains
# -----------------------------------------------------------------------------

FAULT_TYPE_ORDER: List[str] = [
    "cpu_spike",
    "dependency_timeout",
    "jvm_heap_spike",
    "memory_pressure",
    "network_latency",
    "packet_loss",
    "restart_loop",
    "traffic_surge",
]

TARGET_SERVICE_ORDER: List[str] = [
    "checkout",
    "payment",
    "catalog",
    "search",
    "auth",
    "gateway",
    "inventory",
    "unknown",
]

NUMERIC_FEATURE_NAMES: List[str] = [
    "critical_service_flag",
    "affected_services_count",
    "latency_p95_delta",
    "error_rate_delta",
    "restart_count",
    "cpu_usage_delta",
    "memory_usage_delta",
    "alert_count",
    "log_anomaly_score",
    "k8s_event_count",
]

FEATURE_NAMES: List[str] = (
    [f"fault_type__{name}" for name in FAULT_TYPE_ORDER]
    + [f"target_service__{name}" for name in TARGET_SERVICE_ORDER]
    + NUMERIC_FEATURE_NAMES
)

if len(FEATURE_NAMES) != MODEL_INPUT_DIM:
    raise ValueError(
        f"Feature contract mismatch: expected {MODEL_INPUT_DIM}, got {len(FEATURE_NAMES)}"
    )


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------

def fault_type_to_one_hot(fault_type: str) -> List[float]:
    # We intentionally do not include "unknown" in FAULT_TYPE_ORDER because the
    # current served model expects exactly 8 fault-type slots.
    normalized = fault_type if fault_type in FAULT_TYPE_ORDER else "traffic_surge"
    return [1.0 if item == normalized else 0.0 for item in FAULT_TYPE_ORDER]


def target_service_to_one_hot(service: str) -> List[float]:
    normalized = service if service in TARGET_SERVICE_ORDER else "unknown"
    return [1.0 if item == normalized else 0.0 for item in TARGET_SERVICE_ORDER]


def feature_name_to_index() -> Dict[str, int]:
    return {name: idx for idx, name in enumerate(FEATURE_NAMES)}


def contract_summary() -> Dict[str, object]:
    return {
        "model_name": MODEL_NAME,
        "input_name": MODEL_INPUT_NAME,
        "input_datatype": MODEL_INPUT_DATATYPE,
        "input_dim": MODEL_INPUT_DIM,
        "label_order": LABEL_ORDER,
        "fault_type_order": FAULT_TYPE_ORDER,
        "target_service_order": TARGET_SERVICE_ORDER,
        "numeric_feature_names": NUMERIC_FEATURE_NAMES,
        "feature_names": FEATURE_NAMES,
    }
