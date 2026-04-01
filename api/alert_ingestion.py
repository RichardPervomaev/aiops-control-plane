from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AlertWebhookRequest(BaseModel):
    source: str = Field(default="unknown", description="grafana | alertmanager | zabbix | custom")
    alert_name: str
    service: str = Field(default="unknown")
    status: str = Field(default="firing")
    labels: Dict[str, Any] = Field(default_factory=dict)
    annotations: Dict[str, Any] = Field(default_factory=dict)
    values: Dict[str, float] = Field(default_factory=dict)
    starts_at: Optional[str] = None
    raw_payload: Dict[str, Any] = Field(default_factory=dict)


class InvestigationSummary(BaseModel):
    why: List[str]
    next_steps: List[str]
    signal_snapshot: Dict[str, Any]


def _as_float(values: Dict[str, Any], key: str, default: float = 0.0) -> float:
    try:
        value = values.get(key, default)
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def infer_fault_type(values: Dict[str, float], labels: Dict[str, Any]) -> str:
    if labels.get("fault_type"):
        return str(labels["fault_type"])

    cpu = _as_float(values, "cpu_usage_percent")
    memory = _as_float(values, "memory_usage_percent")
    heap = _as_float(values, "jvm_heap_usage_percent")
    latency = _as_float(values, "latency_p95_ms")
    error_rate = _as_float(values, "error_rate_percent")
    restart_count = _as_float(values, "restart_count")
    k8s_event_count = _as_float(values, "k8s_event_count")
    traffic = _as_float(values, "traffic_rps")

    if restart_count >= 5:
        return "restart_loop"
    if heap >= 95 or memory >= 90:
        return "memory_pressure"
    if error_rate >= 35 and latency >= 180:
        return "dependency_timeout"
    if latency >= 240 and error_rate >= 20:
        return "packet_loss"
    if traffic >= 1000 and latency >= 150:
        return "traffic_surge"
    if latency >= 180:
        return "network_latency"
    if cpu >= 90:
        return "cpu_spike"

    return "network_latency"


def build_incident_from_alert(payload: AlertWebhookRequest) -> Dict[str, Any]:
    values = payload.values
    labels = payload.labels

    service = (
        payload.service
        or str(labels.get("service", "unknown"))
        or "unknown"
    )

    critical_service_flag = int(labels.get("critical_service_flag", 1))
    affected_services_count = int(labels.get("affected_services_count", 1))

    latency_p95_delta = _as_float(values, "latency_p95_ms", 0.0)
    error_rate_delta = _as_float(values, "error_rate_percent", 0.0)
    restart_count = int(_as_float(values, "restart_count", 0.0))
    cpu_usage_delta = _as_float(values, "cpu_usage_percent", 0.0)
    memory_usage_delta = max(
        _as_float(values, "memory_usage_percent", 0.0),
        _as_float(values, "jvm_heap_usage_percent", 0.0),
    )
    alert_count = int(_as_float(values, "alert_count", 1.0))
    log_anomaly_score = _as_float(values, "log_anomaly_score", 0.2)
    k8s_event_count = int(_as_float(values, "k8s_event_count", 0.0))

    fault_type = infer_fault_type(values=values, labels=labels)

    return {
        "fault_type": fault_type,
        "target_service": service,
        "critical_service_flag": critical_service_flag,
        "affected_services_count": affected_services_count,
        "latency_p95_delta": latency_p95_delta,
        "error_rate_delta": error_rate_delta,
        "restart_count": restart_count,
        "cpu_usage_delta": cpu_usage_delta,
        "memory_usage_delta": memory_usage_delta,
        "alert_count": alert_count,
        "log_anomaly_score": log_anomaly_score,
        "k8s_event_count": k8s_event_count,
    }


def build_investigation_summary(
    source_payload: AlertWebhookRequest,
    incident: Dict[str, Any],
    ml_result: Dict[str, Any],
) -> InvestigationSummary:
    why: List[str] = []
    next_steps: List[str] = []

    if incident["cpu_usage_delta"] >= 90:
        why.append("CPU usage is critically elevated.")
        next_steps.append("Check top CPU consumers and worker saturation.")

    if incident["memory_usage_delta"] >= 90:
        why.append("Memory / heap pressure is critically elevated.")
        next_steps.append("Inspect memory leaks, heap usage and recent deployments.")

    if incident["latency_p95_delta"] >= 180:
        why.append("Latency is significantly degraded.")
        next_steps.append("Check upstream dependencies, ingress and downstream latency contributors.")

    if incident["error_rate_delta"] >= 10:
        why.append("Error rate is elevated.")
        next_steps.append("Inspect error logs, exception spikes and failing upstream dependencies.")

    if incident["restart_count"] >= 3:
        why.append("Restart activity suggests service instability.")
        next_steps.append("Check pod logs, recent deploys and config/env changes.")

    if incident["affected_services_count"] > 1:
        why.append("Multiple services may be affected.")
        next_steps.append("Assess blast radius and correlate with dependent services.")

    if not why:
        why.append("Alert was enriched and scored by ML using current telemetry context.")
        next_steps.append("Review service metrics and recent changes for confirmation.")

    next_steps.append("Confirm incident status with dashboards and logs before closing.")
    next_steps = list(dict.fromkeys(next_steps))

    signal_snapshot = {
        "source": source_payload.source,
        "alert_name": source_payload.alert_name,
        "status": source_payload.status,
        "service": incident["target_service"],
        "fault_type": incident["fault_type"],
        "latency_p95_delta": incident["latency_p95_delta"],
        "error_rate_delta": incident["error_rate_delta"],
        "restart_count": incident["restart_count"],
        "cpu_usage_delta": incident["cpu_usage_delta"],
        "memory_usage_delta": incident["memory_usage_delta"],
        "alert_count": incident["alert_count"],
        "log_anomaly_score": incident["log_anomaly_score"],
        "k8s_event_count": incident["k8s_event_count"],
        "severity_label": ml_result.get("severity_label"),
        "confidence": ml_result.get("confidence"),
        "page_oncall": ml_result.get("page_oncall"),
    }

    return InvestigationSummary(
        why=why,
        next_steps=next_steps,
        signal_snapshot=signal_snapshot,
    )
