from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional

import requests
from fastapi import FastAPI
from api.incident_lifecycle import initial_status, next_status
from pydantic import BaseModel, Field

from aiops.contracts.model_contract import (
    LABEL_ORDER,
    MODEL_INPUT_DATATYPE,
    MODEL_INPUT_DIM,
    MODEL_INPUT_NAME,
    MODEL_NAME,
    SEVERITY_TO_ID,
    fault_type_to_one_hot,
    target_service_to_one_hot,
)
from api.state_store import build_state_store


TRITON_URL = os.getenv("TRITON_URL", "http://ml-triton:8000")
TRITON_MODEL_NAME = os.getenv("TRITON_MODEL_NAME", MODEL_NAME)
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")
SLACK_SEND_TIMEOUT_SEC = float(os.getenv("SLACK_SEND_TIMEOUT_SEC", "5"))
SLACK_NOTIFY_MIN_SEVERITY = os.getenv("SLACK_NOTIFY_MIN_SEVERITY", "high")
SLACK_NOTIFY_REQUIRE_PAGE = os.getenv("SLACK_NOTIFY_REQUIRE_PAGE", "false").lower() == "true"
PSEUDO_PROD_URL = os.getenv("PSEUDO_PROD_URL", "http://pseudo-prod-service:8010")
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://prometheus:9090")
GRAFANA_URL = os.getenv("GRAFANA_URL", "http://grafana:3000")
AIOPS_STATE_BACKEND = os.getenv("AIOPS_STATE_BACKEND", "file")
AIOPS_STATE_DIR = os.getenv("AIOPS_STATE_DIR", "/var/lib/aiops")
REDIS_URL = os.getenv("REDIS_URL", "redis://ml-redis:6379/0")
REMEDIATION_AUDIT_PATH = os.getenv(
    "REMEDIATION_AUDIT_PATH", os.path.join(AIOPS_STATE_DIR, "remediation_audit.jsonl")
)

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}

app = FastAPI(title="AIOps API")
state_store = build_state_store(
    backend=AIOPS_STATE_BACKEND,
    base_dir=AIOPS_STATE_DIR,
    redis_url=REDIS_URL,
)


class IncidentFeatures(BaseModel):
    fault_type: str = "unknown"
    target_service: str = "unknown"
    critical_service_flag: int = 0
    affected_services_count: int = 1
    latency_p95_delta: float = 0.0
    error_rate_delta: float = 0.0
    restart_count: int = 0
    cpu_usage_delta: float = 0.0
    memory_usage_delta: float = 0.0
    alert_count: int = 0
    log_anomaly_score: float = 0.0
    k8s_event_count: int = 0


class AlertWebhookPayload(BaseModel):
    source: str
    alert_name: str
    service: str
    status: str
    labels: Dict[str, Any] = Field(default_factory=dict)
    annotations: Dict[str, Any] = Field(default_factory=dict)
    values: Dict[str, Any] = Field(default_factory=dict)
    raw_payload: Dict[str, Any] = Field(default_factory=dict)


def build_feature_vector(incident: IncidentFeatures) -> List[float]:
    vector = (
        fault_type_to_one_hot(incident.fault_type)
        + target_service_to_one_hot(incident.target_service)
        + [
            float(incident.critical_service_flag),
            float(incident.affected_services_count),
            float(incident.latency_p95_delta),
            float(incident.error_rate_delta),
            float(incident.restart_count),
            float(incident.cpu_usage_delta),
            float(incident.memory_usage_delta),
            float(incident.alert_count),
            float(incident.log_anomaly_score),
            float(incident.k8s_event_count),
        ]
    )
    if len(vector) != MODEL_INPUT_DIM:
        raise ValueError(
            f"Invalid feature vector size: expected {MODEL_INPUT_DIM}, got {len(vector)}"
        )
    return vector


def argmax(items: Dict[str, float]) -> str:
    return max(items.items(), key=lambda kv: kv[1])[0]


def heuristic_infer(incident: IncidentFeatures) -> Dict[str, Any]:
    score = 0.0
    if incident.critical_service_flag:
        score += 1.0
    if incident.affected_services_count >= 3:
        score += 1.0
    if incident.affected_services_count >= 5:
        score += 1.0
    if incident.latency_p95_delta >= 180:
        score += 2.0
    elif incident.latency_p95_delta >= 100:
        score += 1.0
    if incident.error_rate_delta >= 20:
        score += 2.0
    elif incident.error_rate_delta >= 5:
        score += 1.0
    if incident.restart_count >= 3:
        score += 2.0
    elif incident.restart_count >= 1:
        score += 1.0
    if incident.cpu_usage_delta >= 90:
        score += 1.0
    if incident.memory_usage_delta >= 85:
        score += 1.0
    if incident.log_anomaly_score >= 0.8:
        score += 1.0
    elif incident.log_anomaly_score >= 0.5:
        score += 0.5
    if incident.k8s_event_count >= 5:
        score += 1.0
    if incident.fault_type in {"dependency_timeout", "restart_loop", "packet_loss"}:
        score += 1.0
    if incident.fault_type in {"traffic_surge", "network_latency"}:
        score += 0.5

    if score >= 7.0:
        severity = "critical"
        probs = {"critical": 0.84, "high": 0.14, "medium": 0.02, "low": 0.0}
    elif score >= 5.0:
        severity = "high"
        probs = {"critical": 0.18, "high": 0.72, "medium": 0.09, "low": 0.01}
    elif score >= 2.5:
        severity = "medium"
        probs = {"critical": 0.02, "high": 0.18, "medium": 0.77, "low": 0.03}
    else:
        severity = "low"
        probs = {"critical": 0.0, "high": 0.03, "medium": 0.17, "low": 0.80}

    recommended_action = "Пока достаточно наблюдения, оптимизации нагрузки и проверки autoscaling."
    root_cause_hint = "Требуется дополнительная проверка сигналов."
    page_oncall = severity in {"high", "critical"}

    if incident.fault_type == "dependency_timeout":
        recommended_action = "Срочно проверить зависимый сервис, включить degraded mode / fallback, ограничить ретраи и уведомить on-call."
        root_cause_hint = "Вероятная причина: деградация или таймаут зависимого сервиса / внешнего API."
    elif incident.fault_type == "cpu_spike":
        recommended_action = "Проверить горячие точки CPU, saturation воркеров, масштабирование и очереди."
        root_cause_hint = "Вероятная причина: всплеск CPU, неэффективный код, перегрузка воркеров или рост нагрузки."
    elif incident.fault_type == "restart_loop":
        recommended_action = "Проверить последние деплои, конфиги, crash logs и readiness/liveness probes."
        root_cause_hint = "Вероятная причина: crash loop, bad config, несовместимая версия или ошибка инициализации."
    elif incident.fault_type in {"packet_loss", "network_latency"}:
        recommended_action = "Проверить сетевой путь, downstream connectivity, timeouts и лимиты concurrency."
        root_cause_hint = "Вероятная причина: сеть, межсервисная деградация или перегрузка транспортного слоя."
    elif incident.fault_type == "traffic_surge":
        recommended_action = "Проверить входящий трафик, очереди, масштабирование и rate limiting."
        root_cause_hint = "Вероятная причина: резкий рост нагрузки или lag autoscaling."
    elif incident.fault_type in {"jvm_heap_spike", "memory_pressure"}:
        recommended_action = "Проверить heap/memory profile, leaks, garbage collection и лимиты памяти."
        root_cause_hint = "Вероятная причина: memory pressure или утечка памяти."

    return {
        "severity_id": SEVERITY_TO_ID[severity],
        "severity_label": severity,
        "confidence": probs[severity],
        "probabilities": probs,
        "model_name": "incident_severity_fallback",
        "feature_vector": build_feature_vector(incident),
        "recommended_action": recommended_action,
        "root_cause_hint": root_cause_hint,
        "page_oncall": page_oncall,
        "inference_mode": "fallback",
    }


def _flatten_output_data(raw: Any) -> List[float]:
    if raw is None:
        return []
    if isinstance(raw, list):
        if len(raw) == 0:
            return []
        if len(raw) == len(LABEL_ORDER) and all(not isinstance(x, list) for x in raw):
            return [float(x) for x in raw]
        if len(raw) == 1 and isinstance(raw[0], list):
            return [float(x) for x in raw[0]]
        if all(not isinstance(x, list) for x in raw):
            return [float(x) for x in raw]
    return []


def _extract_probabilities_from_triton_body(body: Dict[str, Any]) -> Dict[str, float]:
    outputs = body.get("outputs", [])
    if not outputs:
        raise ValueError("Triton returned no outputs")

    for output in outputs:
        flat = _flatten_output_data(output.get("data", []))
        if len(flat) == len(LABEL_ORDER):
            return {label: float(flat[idx]) for idx, label in enumerate(LABEL_ORDER)}

    for output in outputs:
        shape = output.get("shape", [])
        flat = _flatten_output_data(output.get("data", []))
        if shape in ([1, len(LABEL_ORDER)], [len(LABEL_ORDER)]) and len(flat) == len(LABEL_ORDER):
            return {label: float(flat[idx]) for idx, label in enumerate(LABEL_ORDER)}

    raise ValueError(
        f"Could not extract probability vector from Triton response. Raw outputs: {json.dumps(outputs, ensure_ascii=False)[:2000]}"
    )


def triton_infer(incident: IncidentFeatures) -> Dict[str, Any]:
    feature_vector = build_feature_vector(incident)
    infer_url = f"{TRITON_URL}/v2/models/{TRITON_MODEL_NAME}/infer"
    payload = {
        "inputs": [
            {
                "name": MODEL_INPUT_NAME,
                "shape": [1, len(feature_vector)],
                "datatype": MODEL_INPUT_DATATYPE,
                "data": [feature_vector],
            }
        ]
    }
    r = requests.post(infer_url, json=payload, timeout=10)
    r.raise_for_status()
    probs = _extract_probabilities_from_triton_body(r.json())
    severity = argmax(probs)

    fallback = heuristic_infer(incident)
    fallback.update(
        {
            "severity_id": SEVERITY_TO_ID[severity],
            "severity_label": severity,
            "confidence": probs[severity],
            "probabilities": probs,
            "model_name": TRITON_MODEL_NAME,
            "feature_vector": feature_vector,
            "inference_mode": "triton",
        }
    )
    return fallback


def score_incident(incident: IncidentFeatures) -> Dict[str, Any]:
    try:
        return triton_infer(incident)
    except Exception as e:
        fallback = heuristic_infer(incident)
        fallback["fallback_reason"] = str(e)
        fallback["triton_model_name"] = TRITON_MODEL_NAME
        return fallback


def severity_allowed_for_slack(severity: str) -> bool:
    return SEVERITY_ORDER.get(severity, -1) >= SEVERITY_ORDER.get(
        SLACK_NOTIFY_MIN_SEVERITY, 2
    )


def normalize_alert_to_incident(payload: AlertWebhookPayload) -> IncidentFeatures:
    labels = payload.labels or {}
    values = payload.values or {}

    fault_type = "unknown"
    cpu = float(values.get("cpu_usage_percent", 0.0))
    memory = float(values.get("memory_usage_percent", 0.0))
    latency = float(values.get("latency_p95_ms", 0.0))
    error_rate = float(values.get("error_rate_percent", 0.0))
    restarts = int(values.get("restart_count", 0))

    if cpu >= 85:
        fault_type = "cpu_spike"
    elif memory >= 85:
        fault_type = "memory_pressure"
    elif restarts >= 3:
        fault_type = "restart_loop"
    elif latency >= 180 and error_rate >= 20:
        fault_type = "dependency_timeout"
    elif latency >= 150:
        fault_type = "network_latency"
    elif payload.alert_name.lower().startswith("dependencytimeout"):
        fault_type = "dependency_timeout"

    return IncidentFeatures(
        fault_type=fault_type,
        target_service=payload.service,
        critical_service_flag=int(labels.get("critical_service_flag", 0)),
        affected_services_count=int(labels.get("affected_services_count", 1)),
        latency_p95_delta=latency,
        error_rate_delta=error_rate,
        restart_count=restarts,
        cpu_usage_delta=cpu,
        memory_usage_delta=memory,
        alert_count=int(values.get("alert_count", 0)),
        log_anomaly_score=float(values.get("log_anomaly_score", 0.0)),
        k8s_event_count=int(values.get("k8s_event_count", 0)),
    )


def choose_action(incident: IncidentFeatures, ml_decision: Dict[str, Any]) -> Optional[str]:
    if incident.fault_type == "dependency_timeout":
        return "enable_degraded_mode"
    if incident.fault_type == "cpu_spike":
        return "scale_out_workers"
    if incident.fault_type in {"jvm_heap_spike", "memory_pressure"}:
        return "enable_memory_protection"
    if incident.fault_type == "restart_loop":
        return "restart_service_simulation"
    if incident.fault_type in {"network_latency", "packet_loss", "traffic_surge"}:
        return "reduce_concurrency"
    if ml_decision.get("severity_label") in {"high", "critical"}:
        return "reduce_concurrency"
    return None


def fetch_pseudo_prod_metrics() -> Dict[str, float]:
    r = requests.get(f"{PSEUDO_PROD_URL}/metrics", timeout=5)
    r.raise_for_status()
    metrics: Dict[str, float] = {}
    for line in r.text.splitlines():
        line = line.strip()
        if not line or " " not in line:
            continue
        metric_part, value_part = line.rsplit(" ", 1)
        metric_name = metric_part.split("{", 1)[0]
        try:
            metrics[metric_name] = float(value_part)
        except ValueError:
            continue
    return metrics


def validate_remediation(before: Dict[str, float], after: Dict[str, float]) -> Dict[str, Any]:
    before_latency = before.get("aiops_latency_p95_ms", 0.0)
    after_latency = after.get("aiops_latency_p95_ms", 0.0)
    before_error = before.get("aiops_error_rate_percent", 0.0)
    after_error = after.get("aiops_error_rate_percent", 0.0)
    improved = (after_latency <= before_latency) and (after_error <= before_error)
    return {
        "status": "improved" if improved else "failed",
        "reason": "latency/error improved" if improved else "no clear metric improvement detected",
        "before": {"latency_p95_ms": before_latency, "error_rate_percent": before_error},
        "after": {"latency_p95_ms": after_latency, "error_rate_percent": after_error},
    }


def append_audit_record(record: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(REMEDIATION_AUDIT_PATH), exist_ok=True)
    with open(REMEDIATION_AUDIT_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    state_store.append_event("remediation_audit", record)


def persist_incident_event(event: Dict[str, Any]) -> None:
    state_store.append_event("incident_history", event)


def persist_chaos_summary(record: Dict[str, Any]) -> None:
    current = state_store.read_doc("chaos_summary") or []
    if not isinstance(current, list):
        current = []
    current.append(record)
    state_store.write_doc("chaos_summary", current[-100:])


def run_autonomous_remediation(
    alert_source: str,
    alert_name: str,
    incident: Dict[str, Any],
    ml_decision: Dict[str, Any],
) -> Dict[str, Any]:
    incident_obj = IncidentFeatures(**incident)
    action = choose_action(incident_obj, ml_decision)

    if not action:
        audit = {
            "ts": time.time(),
            "alert_source": alert_source,
            "alert_name": alert_name,
            "incident": incident,
            "ml_decision": ml_decision,
            "autonomous_action": None,
            "execution_status": "skipped",
            "validation_status": "not-run",
            "reason": "no action selected",
        }
        append_audit_record(audit)
        return {
            "autonomous_action": None,
            "execution_status": "skipped",
            "validation_status": "not-run",
            "audit_record": audit,
        }

    before_metrics = fetch_pseudo_prod_metrics()
    exec_resp = requests.post(
        f"{PSEUDO_PROD_URL}/remediation/execute",
        json={"service": incident_obj.target_service, "action": action, "incident": incident},
        timeout=10,
    )
    exec_resp.raise_for_status()
    execution_body = exec_resp.json()

    time.sleep(1.0)
    after_metrics = fetch_pseudo_prod_metrics()
    validation = validate_remediation(before_metrics, after_metrics)

    audit = {
        "ts": time.time(),
        "alert_source": alert_source,
        "alert_name": alert_name,
        "incident": incident,
        "ml_decision": ml_decision,
        "autonomous_action": action,
        "execution_status": "executed",
        "execution_result": execution_body,
        "validation_status": validation["status"],
        "validation_reason": validation["reason"],
        "before_metrics": validation["before"],
        "after_metrics": validation["after"],
    }
    append_audit_record(audit)
    persist_chaos_summary(
        {
            "scenario": alert_name,
            "normalized_fault_type": incident_obj.fault_type,
            "severity": ml_decision.get("severity_label"),
            "autonomous_action": action,
            "validation_status": validation["status"],
        }
    )

    return {
        "autonomous_action": action,
        "execution_status": "executed",
        "execution_result": execution_body,
        "validation_status": validation["status"],
        "validation_reason": validation["reason"],
        "before_metrics": validation["before"],
        "after_metrics": validation["after"],
        "audit_record": audit,
    }


def build_notification_text(
    source: str,
    alert_name: str,
    service: str,
    status: str,
    incident: IncidentFeatures,
    ml_decision: Dict[str, Any],
    investigation_summary: Dict[str, Any],
) -> Dict[str, str]:
    why = investigation_summary.get("why", [])
    next_steps = investigation_summary.get("next_steps", [])
    probs = ml_decision.get("probabilities", {})

    markdown = "\n".join(
        [
            f"## [AIOps] {alert_name}",
            "",
            f"**Service:** `{service}`",
            f"**Source:** `{source}`",
            f"**Status:** `{status}`",
            f"**Fault type:** `{incident.fault_type}`",
            "",
            "### ML decision",
            f"- **Severity:** `{ml_decision.get('severity_label')}`",
            f"- **Confidence:** `{ml_decision.get('confidence', 0.0):.4f}`",
            f"- **Page on-call:** `{'yes' if ml_decision.get('page_oncall') else 'no'}`",
            "",
            "### Why",
            *[f"- {x}" for x in why],
            "",
            "### What to do",
            *[f"- {x}" for x in next_steps],
            "",
            "### Root cause hint",
            f"- {ml_decision.get('root_cause_hint')}",
            "",
            "### Recommended action",
            f"- {ml_decision.get('recommended_action')}",
            "",
            "### Class probabilities",
            f"- critical: {probs.get('critical', 0.0):.4f}",
            f"- high: {probs.get('high', 0.0):.4f}",
            f"- medium: {probs.get('medium', 0.0):.4f}",
            f"- low: {probs.get('low', 0.0):.4f}",
        ]
    )

    plain = "\n".join(
        [
            f"[AIOps] {alert_name}",
            f"Service: {service}",
            f"Source: {source}",
            f"Status: {status}",
            f"Fault type: {incident.fault_type}",
            "",
            "ML decision:",
            f"- Severity: {ml_decision.get('severity_label')}",
            f"- Confidence: {ml_decision.get('confidence', 0.0):.4f}",
            f"- Page on-call: {'yes' if ml_decision.get('page_oncall') else 'no'}",
            "",
            "Why:",
            *[f"- {x}" for x in why],
            "",
            "What to do:",
            *[f"- {x}" for x in next_steps],
            "",
            "Root cause hint:",
            f"- {ml_decision.get('root_cause_hint')}",
            "",
            "Recommended action:",
            f"- {ml_decision.get('recommended_action')}",
            "",
            "Class probabilities:",
            f"- critical: {probs.get('critical', 0.0):.4f}",
            f"- high: {probs.get('high', 0.0):.4f}",
            f"- medium: {probs.get('medium', 0.0):.4f}",
            f"- low: {probs.get('low', 0.0):.4f}",
        ]
    )
    return {"notification_text_markdown": markdown, "notification_text_plain": plain}


def maybe_send_slack(markdown_text: str, severity: str, page_oncall: bool) -> Dict[str, Any]:
    if not SLACK_WEBHOOK_URL:
        return {"sent": False, "reason": "missing webhook"}
    if not severity_allowed_for_slack(severity):
        return {"sent": False, "reason": "severity below threshold"}
    if SLACK_NOTIFY_REQUIRE_PAGE and not page_oncall:
        return {"sent": False, "reason": "page_oncall required"}
    try:
        r = requests.post(
            SLACK_WEBHOOK_URL,
            json={"text": markdown_text},
            timeout=SLACK_SEND_TIMEOUT_SEC,
        )
        return {"sent": r.status_code == 200, "status_code": r.status_code, "response_text": r.text[:1000]}
    except Exception as e:
        return {"sent": False, "reason": str(e)}


def _safe_get_json(url: str) -> Dict[str, Any]:
    try:
        r = requests.get(url, timeout=3)
        r.raise_for_status()
        return {"up": True, "status_code": r.status_code}
    except Exception as exc:
        return {"up": False, "error": str(exc)}


def _build_services_state(
    incidents: List[Dict[str, Any]], remediations: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    services: Dict[str, Dict[str, Any]] = {}

    for item in incidents:
        service = (
            item.get("service")
            or item.get("normalized_incident", {}).get("target_service")
            or "unknown"
        )
        sev = item.get("ml_decision", {}).get("severity_label", "low")
        services.setdefault(
            service,
            {
                "name": service,
                "namespace": "ml-platform",
                "team": "sre",
                "health": "healthy",
                "riskScore": 0,
                "autoRemediation": True,
                "lastAction": "-",
            },
        )
        services[service]["riskScore"] = max(
            services[service]["riskScore"], SEVERITY_ORDER.get(sev, 0) + 1
        )
        if sev in {"critical", "high"}:
            services[service]["health"] = "incident"
        elif sev == "medium" and services[service]["health"] == "healthy":
            services[service]["health"] = "degraded"

    for row in remediations:
        service = row.get("incident", {}).get("target_service", "unknown")
        services.setdefault(
            service,
            {
                "name": service,
                "namespace": "ml-platform",
                "team": "sre",
                "health": "healthy",
                "riskScore": 0,
                "autoRemediation": True,
                "lastAction": "-",
            },
        )
        services[service]["lastAction"] = (
            row.get("autonomous_action") or row.get("execution_status") or "-"
        )

    return list(services.values())


@app.get("/health")
def health() -> Dict[str, Any]:
    return {"status": "healthy", "state_store": state_store.health()}


@app.get("/aiops/portal/state")
def portal_state() -> Dict[str, Any]:
    incidents = list(reversed(state_store.read_events("incident_history", limit=50)))
    remediations = list(reversed(state_store.read_events("remediation_audit", limit=50)))
    chaos_summary = state_store.read_doc("chaos_summary") or []

    health_map = {
        "api": {"up": True},
        "pseudo_prod": _safe_get_json(f"{PSEUDO_PROD_URL}/health"),
        "triton": _safe_get_json(f"{TRITON_URL}/v2/health/ready"),
        "prometheus": _safe_get_json(f"{PROMETHEUS_URL}/-/ready"),
        "grafana": _safe_get_json(f"{GRAFANA_URL}/api/health"),
        "state_store": {"up": True, **state_store.health()},
    }

    critical_high = sum(
        1
        for i in incidents
        if i.get("ml_decision", {}).get("severity_label") in {"critical", "high"}
    )
    successful = sum(1 for r in remediations if r.get("validation_status") == "improved")
    services_state = _build_services_state(incidents, remediations)

    kpis = {
        "clusters": 1,
        "services": len(services_state),
        "activeIncidents": len(incidents),
        "criticalHigh": critical_high,
        "autoActions": len(remediations),
        "successful": successful,
    }

    return {
        "kpis": kpis,
        "health": health_map,
        "incidents": incidents,
        "remediations": remediations,
        "chaosSummary": chaos_summary[-20:] if isinstance(chaos_summary, list) else [],
        "latestIncident": incidents[0] if incidents else None,
        "servicesState": services_state,
        "integrations": [
            {"name": "Triton Inference Server", "status": "up" if health_map["triton"].get("up") else "degraded"},
            {"name": "Prometheus", "status": "up" if health_map["prometheus"].get("up") else "degraded"},
            {"name": "Grafana", "status": "up" if health_map["grafana"].get("up") else "degraded"},
            {"name": "Pseudo Prod", "status": "up" if health_map["pseudo_prod"].get("up") else "degraded"},
        ],
        "generatedAt": time.time(),
    }


@app.post("/aiops/incidents/score")
def incidents_score(incident: IncidentFeatures) -> Dict[str, Any]:
    result = score_incident(incident)
    persist_incident_event(
        {
            "ts": time.time(),
            "source": "direct_score",
            "alert_name": "manual-score",
            "service": incident.target_service,
            "status": "scored",
            "normalized_incident": incident.model_dump(),
            "ml_decision": result,
        }
    )
    return result


@app.post("/aiops/alerts/webhook")
def alerts_webhook(payload: AlertWebhookPayload) -> Dict[str, Any]:
    incident = normalize_alert_to_incident(payload)
    ml_decision = score_incident(incident)

    response = {
        "ts": time.time(),
        "source": payload.source,
        "alert_name": payload.alert_name,
        "service": payload.service,
        "status": payload.status,
        "normalized_incident": incident.model_dump(),
        "lifecycle_status": initial_status(),
        "ml_decision": ml_decision,
    }
    persist_incident_event(response)
    return response


@app.post("/aiops/alerts/webhook/notify")
def alerts_webhook_notify(payload: AlertWebhookPayload) -> Dict[str, Any]:
    incident = normalize_alert_to_incident(payload)
    ml_decision = score_incident(incident)

    investigation_summary = {
        "why": [],
        "next_steps": [],
        "signal_snapshot": {
            "source": payload.source,
            "alert_name": payload.alert_name,
            "status": payload.status,
            "service": payload.service,
            "fault_type": incident.fault_type,
            "latency_p95_delta": incident.latency_p95_delta,
            "error_rate_delta": incident.error_rate_delta,
            "restart_count": incident.restart_count,
            "cpu_usage_delta": incident.cpu_usage_delta,
            "memory_usage_delta": incident.memory_usage_delta,
            "alert_count": incident.alert_count,
            "log_anomaly_score": incident.log_anomaly_score,
            "k8s_event_count": incident.k8s_event_count,
            "severity_label": ml_decision.get("severity_label"),
            "confidence": ml_decision.get("confidence"),
            "page_oncall": ml_decision.get("page_oncall"),
        },
    }

    if incident.cpu_usage_delta >= 85:
        investigation_summary["why"].append("CPU usage is critically elevated.")
        investigation_summary["next_steps"].append(
            "Check top CPU consumers and worker saturation."
        )
    if incident.latency_p95_delta >= 150:
        investigation_summary["why"].append("Latency is significantly degraded.")
        investigation_summary["next_steps"].append(
            "Check dependency latency, downstream timeouts and retry storms."
        )
    if incident.error_rate_delta >= 10:
        investigation_summary["why"].append("Error rate is significantly elevated.")
        investigation_summary["next_steps"].append(
            "Check logs, recent deploys and downstream failures."
        )
    if not investigation_summary["next_steps"]:
        investigation_summary["next_steps"].append(
            "Confirm incident status with dashboards and logs before closing."
        )

    texts = build_notification_text(
        payload.source,
        payload.alert_name,
        payload.service,
        payload.status,
        incident,
        ml_decision,
        investigation_summary,
    )

    slack_result = maybe_send_slack(
        texts["notification_text_markdown"],
        ml_decision.get("severity_label", "low"),
        ml_decision.get("page_oncall", False),
    )

    response = {
        "ts": time.time(),
        "source": payload.source,
        "alert_name": payload.alert_name,
        "service": payload.service,
        "status": payload.status,
        "normalized_incident": incident.model_dump(),
        "lifecycle_status": initial_status(),
        "ml_decision": ml_decision,
        "investigation_summary": investigation_summary,
        **texts,
        "slack_result": slack_result,
    }
    persist_incident_event(response)
    return response


@app.post("/aiops/alerts/webhook/autoremediate")
def alerts_webhook_autoremediate(payload: AlertWebhookPayload) -> Dict[str, Any]:
    incident = normalize_alert_to_incident(payload)
    ml_decision = score_incident(incident)

    result = run_autonomous_remediation(
        alert_source=payload.source,
        alert_name=payload.alert_name,
        incident=incident.model_dump(),
        ml_decision=ml_decision,
    )

    response = {
        "ts": time.time(),
        "source": payload.source,
        "alert_name": payload.alert_name,
        "service": payload.service,
        "status": payload.status,
        "normalized_incident": incident.model_dump(),
        "lifecycle_status": initial_status(),
        "ml_decision": ml_decision,
        **result,
    }
    persist_incident_event(response)
    return response


@app.get("/aiops/portal/state")
def get_portal_state():
    return {
        "kpis": {
            "total_incidents": 0,
            "critical_open": 0,
            "auto_remediations": 0,
            "success_rate": 0.0
        },
        "health": {
            "api": "ok",
            "triton": "unknown",
            "pseudo_prod": "unknown",
            "prometheus": "unknown",
            "grafana": "unknown"
        },
        "incidents": [],
        "remediations": [],
        "chaosSummary": {}
    }
