from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import requests


PSEUDO_PROD_REMEDIATION_URL = os.getenv(
    "PSEUDO_PROD_REMEDIATION_URL",
    "http://pseudo-prod-service:8010/remediation/execute",
)
PSEUDO_PROD_METRICS_URL = os.getenv(
    "PSEUDO_PROD_METRICS_URL",
    "http://pseudo-prod-service:8010/metrics",
)
REMEDIATION_AUDIT_FILE = Path(
    os.getenv(
        "AIOPS_REMEDIATION_AUDIT_FILE",
        "/tmp/remediation_audit.jsonl",
    )
)
REMEDIATION_TIMEOUT_SEC = float(os.getenv("REMEDIATION_TIMEOUT_SEC", "10"))
REMEDIATION_VALIDATION_DELAY_SEC = float(os.getenv("REMEDIATION_VALIDATION_DELAY_SEC", "2"))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_incident_analysis(
    incident: Dict[str, Any],
    ml_decision: Dict[str, Any],
) -> Dict[str, Any]:
    fault_type = incident.get("fault_type", "unknown")
    severity = ml_decision.get("severity_label", "low")
    confidence = float(ml_decision.get("confidence", 0.0))
    affected_services_count = int(incident.get("affected_services_count", 1))
    critical_service_flag = int(incident.get("critical_service_flag", 0))
    error_rate = float(incident.get("error_rate_delta", 0.0))
    latency = float(incident.get("latency_p95_delta", 0.0))
    cpu = float(incident.get("cpu_usage_delta", 0.0))
    memory = float(incident.get("memory_usage_delta", 0.0))
    restarts = int(incident.get("restart_count", 0))

    if affected_services_count >= 5:
        blast_radius = "high"
    elif affected_services_count >= 3:
        blast_radius = "medium"
    else:
        blast_radius = "low"

    root_cause_hypothesis = {
        "dependency_timeout": "downstream dependency degradation or timeout",
        "memory_pressure": "memory leak or memory saturation",
        "restart_loop": "crash loop or bad config/deployment",
        "cpu_spike": "temporary worker saturation or load spike",
        "network_latency": "network or dependency latency degradation",
        "packet_loss": "network instability or transport degradation",
        "traffic_surge": "sudden load increase or autoscaling lag",
    }.get(fault_type, "unknown cause requires further inspection")

    user_impact_likelihood = "low"
    if error_rate >= 20 or latency >= 180:
        user_impact_likelihood = "high"
    elif error_rate >= 5 or latency >= 100:
        user_impact_likelihood = "medium"

    safe_for_auto_remediation = False
    if severity in {"high", "critical"} and confidence >= 0.45:
        safe_for_auto_remediation = True
    if fault_type == "cpu_spike" and cpu >= 90:
        safe_for_auto_remediation = True
    if fault_type == "memory_pressure" and memory >= 85:
        safe_for_auto_remediation = True
    if fault_type == "restart_loop" and restarts >= 3:
        safe_for_auto_remediation = True

    return {
        "fault_type": fault_type,
        "severity_label": severity,
        "confidence": confidence,
        "root_cause_hypothesis": root_cause_hypothesis,
        "blast_radius": blast_radius,
        "critical_service": critical_service_flag == 1,
        "user_impact_likelihood": user_impact_likelihood,
        "safe_for_auto_remediation": safe_for_auto_remediation,
        "evidence": {
            "latency_p95_delta": latency,
            "error_rate_delta": error_rate,
            "cpu_usage_delta": cpu,
            "memory_usage_delta": memory,
            "restart_count": restarts,
            "affected_services_count": affected_services_count,
        },
    }


def select_remediation_action(
    incident: Dict[str, Any],
    ml_decision: Dict[str, Any],
    analysis: Dict[str, Any],
) -> Dict[str, Any]:
    fault_type = incident.get("fault_type", "unknown")
    severity = ml_decision.get("severity_label", "low")

    if not analysis.get("safe_for_auto_remediation", False):
        return {
            "action": None,
            "mode": "no_auto_action",
            "risk_level": "n/a",
            "reason": "incident is not marked safe for automatic remediation",
            "expected_effect": "no automatic change",
            "rollback_available": False,
        }

    action_map = {
        "dependency_timeout": {
            "action": "enable_degraded_mode",
            "risk_level": "low",
            "expected_effect": "reduce downstream pressure and lower user-facing errors",
            "rollback_available": True,
        },
        "cpu_spike": {
            "action": "scale_out_workers",
            "risk_level": "low",
            "expected_effect": "increase processing capacity and reduce saturation",
            "rollback_available": True,
        },
        "memory_pressure": {
            "action": "enable_memory_protection",
            "risk_level": "low",
            "expected_effect": "lower memory pressure and protect service stability",
            "rollback_available": True,
        },
        "restart_loop": {
            "action": "restart_service_simulation",
            "risk_level": "medium",
            "expected_effect": "recover service from unstable loop state",
            "rollback_available": False,
        },
        "network_latency": {
            "action": "reduce_concurrency",
            "risk_level": "low",
            "expected_effect": "reduce contention and stabilize latency",
            "rollback_available": True,
        },
        "packet_loss": {
            "action": "reduce_concurrency",
            "risk_level": "low",
            "expected_effect": "reduce transport pressure and improve request success",
            "rollback_available": True,
        },
        "traffic_surge": {
            "action": "scale_out_workers",
            "risk_level": "low",
            "expected_effect": "increase capacity under temporary load surge",
            "rollback_available": True,
        },
    }

    selected = action_map.get(fault_type)
    if not selected:
        return {
            "action": None,
            "mode": "no_auto_action",
            "risk_level": "n/a",
            "reason": f"no allowed remediation mapped for fault_type '{fault_type}'",
            "expected_effect": "no automatic change",
            "rollback_available": False,
        }

    return {
        "action": selected["action"],
        "mode": "automatic",
        "risk_level": selected["risk_level"],
        "reason": f"fault_type '{fault_type}' severity '{severity}' matched safe remediation policy",
        "expected_effect": selected["expected_effect"],
        "rollback_available": selected["rollback_available"],
    }


def parse_prometheus_text(text: str) -> Dict[str, float]:
    result: Dict[str, float] = {}

    text = text.strip()

    # Если пришла JSON-строка вида "aiops_metric ...\n..."
    if text.startswith('"') and text.endswith('"'):
        try:
            text = json.loads(text)
        except Exception:
            pass

    # Если вдруг пришел JSON-объект
    elif text.startswith("{") and text.endswith("}"):
        try:
            obj = json.loads(text)
            if isinstance(obj, dict):
                for value in obj.values():
                    if isinstance(value, str) and "aiops_" in value:
                        text = value
                        break
        except Exception:
            pass

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        parts = line.split()
        if len(parts) < 2:
            continue

        metric_part = parts[0]
        value_part = parts[-1]
        metric_name = metric_part.split("{", 1)[0]

        try:
            result[metric_name] = float(value_part)
        except Exception:
            continue

    return result

def fetch_metrics_snapshot() -> Dict[str, Any]:
    response = requests.get(PSEUDO_PROD_METRICS_URL, timeout=REMEDIATION_TIMEOUT_SEC)
    response.raise_for_status()

    raw_text = response.text
    parsed = parse_prometheus_text(raw_text)

    return {
        "parsed_metrics": parsed,
        "raw_preview": raw_text[:2000],
        "content_type": response.headers.get("content-type", ""),
        "status_code": response.status_code,
    }


def execute_remediation(
    service: str,
    action: Optional[str],
    incident: Dict[str, Any],
) -> Dict[str, Any]:
    if not action:
        return {
            "executed": False,
            "status": "skipped",
            "reason": "no automatic remediation action selected",
        }

    payload = {
        "service": service,
        "action": action,
        "incident": incident,
    }

    try:
        response = requests.post(
            PSEUDO_PROD_REMEDIATION_URL,
            json=payload,
            timeout=REMEDIATION_TIMEOUT_SEC,
        )
        return {
            "executed": response.status_code == 200,
            "status": "ok" if response.status_code == 200 else "error",
            "status_code": response.status_code,
            "response_text": response.text[:1000],
        }
    except Exception as e:
        return {
            "executed": False,
            "status": "error",
            "reason": str(e),
        }


def validate_remediation(
    action: Optional[str],
    before_snapshot: Dict[str, Any],
    after_snapshot: Dict[str, Any],
) -> Dict[str, Any]:
    if not action:
        return {
            "validated": False,
            "improved": False,
            "reason": "no action executed",
            "before_metrics": {},
            "after_metrics": {},
        }

    before_metrics = before_snapshot.get("parsed_metrics", {})
    after_metrics = after_snapshot.get("parsed_metrics", {})

    if not before_metrics or not after_metrics:
        return {
            "validated": True,
            "improved": False,
            "reason": "metrics snapshot parsing failed or returned empty result",
            "before_metrics": before_metrics,
            "after_metrics": after_metrics,
            "before_raw_preview": before_snapshot.get("raw_preview", ""),
            "after_raw_preview": after_snapshot.get("raw_preview", ""),
            "before_content_type": before_snapshot.get("content_type", ""),
            "after_content_type": after_snapshot.get("content_type", ""),
        }

    latency_before = before_metrics.get("aiops_latency_p95_ms", 0.0)
    latency_after = after_metrics.get("aiops_latency_p95_ms", 0.0)
    error_before = before_metrics.get("aiops_error_rate_percent", 0.0)
    error_after = after_metrics.get("aiops_error_rate_percent", 0.0)
    cpu_before = before_metrics.get("aiops_cpu_usage_percent", 0.0)
    cpu_after = after_metrics.get("aiops_cpu_usage_percent", 0.0)
    memory_before = before_metrics.get("aiops_memory_usage_percent", 0.0)
    memory_after = after_metrics.get("aiops_memory_usage_percent", 0.0)
    heap_before = before_metrics.get("aiops_jvm_heap_usage_percent", 0.0)
    heap_after = after_metrics.get("aiops_jvm_heap_usage_percent", 0.0)

    improvements = []

    if latency_after < latency_before:
        improvements.append("latency improved")
    if error_after < error_before:
        improvements.append("error rate improved")
    if cpu_after < cpu_before:
        improvements.append("cpu improved")
    if memory_after < memory_before:
        improvements.append("memory improved")
    if heap_after < heap_before:
        improvements.append("heap improved")

    improved = len(improvements) > 0

    return {
        "validated": True,
        "improved": improved,
        "reason": ", ".join(improvements) if improvements else "no clear metric improvement detected",
        "before_metrics": before_metrics,
        "after_metrics": after_metrics,
    }


def append_audit_record(record: Dict[str, Any]) -> None:
    REMEDIATION_AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with REMEDIATION_AUDIT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def run_autonomous_remediation(
    alert_source: str,
    alert_name: str,
    incident: Dict[str, Any],
    ml_decision: Dict[str, Any],
) -> Dict[str, Any]:
    analysis = build_incident_analysis(incident, ml_decision)
    selection = select_remediation_action(incident, ml_decision, analysis)

    before_snapshot = fetch_metrics_snapshot()
    execution = execute_remediation(
        service=incident.get("target_service", "unknown"),
        action=selection.get("action"),
        incident=incident,
    )

    time.sleep(REMEDIATION_VALIDATION_DELAY_SEC)
    after_snapshot = fetch_metrics_snapshot()
    validation = validate_remediation(
        action=selection.get("action"),
        before_snapshot=before_snapshot,
        after_snapshot=after_snapshot,
    )

    audit_record = {
        "timestamp": utc_now(),
        "source": alert_source,
        "alert_name": alert_name,
        "service": incident.get("target_service"),
        "incident": incident,
        "ml_decision": ml_decision,
        "analysis": analysis,
        "selection": selection,
        "execution": execution,
        "validation": validation,
    }
    append_audit_record(audit_record)

    return {
        "analysis": analysis,
        "remediation_selection": selection,
        "remediation_execution": execution,
        "remediation_validation": validation,
        "audit_written": True,
        "audit_file": str(REMEDIATION_AUDIT_FILE),
    }
