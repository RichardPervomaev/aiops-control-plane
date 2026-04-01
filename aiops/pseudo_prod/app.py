from __future__ import annotations

import copy
from typing import Dict

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

app = FastAPI(title="AIOps Pseudo Prod Service")


BASE_METRICS = {
    "service": "checkout",
    "jvm_heap_usage_percent": 42.0,
    "latency_p95_ms": 30.0,
    "error_rate_percent": 0.0,
    "restart_count": 0.0,
    "cpu_usage_percent": 25.0,
    "memory_usage_percent": 40.0,
    "affected_services_count": 1.0,
    "alert_count": 0.0,
    "log_anomaly_score": 0.05,
    "k8s_event_count": 0.0,
    "critical_service_flag": 1.0,
}

CURRENT_METRICS = copy.deepcopy(BASE_METRICS)

PSEUDO_PROD_RUNTIME_STATE = {
    "degraded_mode": False,
    "worker_scale": 1,
    "memory_protection": False,
    "concurrency_limit": 100,
    "last_action": None,
}


class ChaosRequest(BaseModel):
    scenario: str


class RemediationRequest(BaseModel):
    service: str
    action: str
    incident: dict


def reset_runtime_state() -> None:
    PSEUDO_PROD_RUNTIME_STATE["degraded_mode"] = False
    PSEUDO_PROD_RUNTIME_STATE["worker_scale"] = 1
    PSEUDO_PROD_RUNTIME_STATE["memory_protection"] = False
    PSEUDO_PROD_RUNTIME_STATE["concurrency_limit"] = 100
    PSEUDO_PROD_RUNTIME_STATE["last_action"] = None


def reset_metrics() -> None:
    CURRENT_METRICS.clear()
    CURRENT_METRICS.update(copy.deepcopy(BASE_METRICS))


def apply_runtime_modifiers() -> None:
    latency = CURRENT_METRICS["latency_p95_ms"]
    error_rate = CURRENT_METRICS["error_rate_percent"]
    cpu = CURRENT_METRICS["cpu_usage_percent"]
    memory = CURRENT_METRICS["memory_usage_percent"]
    heap = CURRENT_METRICS["jvm_heap_usage_percent"]
    restarts = CURRENT_METRICS["restart_count"]

    if PSEUDO_PROD_RUNTIME_STATE["degraded_mode"]:
        latency *= 0.6
        error_rate *= 0.3

    if PSEUDO_PROD_RUNTIME_STATE["worker_scale"] > 1:
        cpu *= 0.75
        latency *= 0.8

    if PSEUDO_PROD_RUNTIME_STATE["memory_protection"]:
        memory *= 0.75
        heap *= 0.75

    if PSEUDO_PROD_RUNTIME_STATE["concurrency_limit"] < 100:
        latency *= 0.8
        error_rate *= 0.8

    if PSEUDO_PROD_RUNTIME_STATE["last_action"] == "restart_service_simulation":
        restarts = max(0.0, restarts - 2.0)
        latency *= 0.85
        error_rate *= 0.85

    CURRENT_METRICS["latency_p95_ms"] = round(latency, 4)
    CURRENT_METRICS["error_rate_percent"] = round(error_rate, 4)
    CURRENT_METRICS["cpu_usage_percent"] = round(cpu, 4)
    CURRENT_METRICS["memory_usage_percent"] = round(memory, 4)
    CURRENT_METRICS["jvm_heap_usage_percent"] = round(heap, 4)
    CURRENT_METRICS["restart_count"] = round(restarts, 4)


def set_scenario_metrics(scenario: str) -> Dict[str, float]:
    reset_metrics()
    reset_runtime_state()

    if scenario == "reset":
        return CURRENT_METRICS

    if scenario == "jvm_heap_spike":
        CURRENT_METRICS["jvm_heap_usage_percent"] = 98.0
        CURRENT_METRICS["memory_usage_percent"] = 91.0
        CURRENT_METRICS["latency_p95_ms"] = 95.0
        CURRENT_METRICS["error_rate_percent"] = 7.0
        CURRENT_METRICS["alert_count"] = 2.0
        CURRENT_METRICS["log_anomaly_score"] = 0.41
        CURRENT_METRICS["k8s_event_count"] = 2.0

    elif scenario == "dependency_timeout":
        CURRENT_METRICS["latency_p95_ms"] = 220.0
        CURRENT_METRICS["error_rate_percent"] = 48.0
        CURRENT_METRICS["restart_count"] = 2.0
        CURRENT_METRICS["cpu_usage_percent"] = 30.0
        CURRENT_METRICS["memory_usage_percent"] = 15.0
        CURRENT_METRICS["affected_services_count"] = 3.0
        CURRENT_METRICS["alert_count"] = 4.0
        CURRENT_METRICS["log_anomaly_score"] = 0.82
        CURRENT_METRICS["k8s_event_count"] = 6.0

    elif scenario == "packet_loss":
        CURRENT_METRICS["latency_p95_ms"] = 190.0
        CURRENT_METRICS["error_rate_percent"] = 24.0
        CURRENT_METRICS["cpu_usage_percent"] = 35.0
        CURRENT_METRICS["memory_usage_percent"] = 45.0
        CURRENT_METRICS["affected_services_count"] = 3.0
        CURRENT_METRICS["alert_count"] = 3.0
        CURRENT_METRICS["log_anomaly_score"] = 0.61
        CURRENT_METRICS["k8s_event_count"] = 4.0

    elif scenario == "restart_loop":
        CURRENT_METRICS["restart_count"] = 4.0
        CURRENT_METRICS["latency_p95_ms"] = 145.0
        CURRENT_METRICS["error_rate_percent"] = 32.0
        CURRENT_METRICS["cpu_usage_percent"] = 58.0
        CURRENT_METRICS["memory_usage_percent"] = 55.0
        CURRENT_METRICS["alert_count"] = 5.0
        CURRENT_METRICS["log_anomaly_score"] = 0.74
        CURRENT_METRICS["k8s_event_count"] = 7.0

    elif scenario == "cpu_spike":
        CURRENT_METRICS["cpu_usage_percent"] = 96.0
        CURRENT_METRICS["memory_usage_percent"] = 58.0
        CURRENT_METRICS["latency_p95_ms"] = 72.0
        CURRENT_METRICS["error_rate_percent"] = 1.0
        CURRENT_METRICS["restart_count"] = 0.0
        CURRENT_METRICS["alert_count"] = 1.0
        CURRENT_METRICS["log_anomaly_score"] = 0.24
        CURRENT_METRICS["k8s_event_count"] = 0.0

    elif scenario == "network_latency":
        CURRENT_METRICS["latency_p95_ms"] = 175.0
        CURRENT_METRICS["error_rate_percent"] = 12.0
        CURRENT_METRICS["cpu_usage_percent"] = 42.0
        CURRENT_METRICS["memory_usage_percent"] = 44.0
        CURRENT_METRICS["affected_services_count"] = 2.0
        CURRENT_METRICS["alert_count"] = 3.0
        CURRENT_METRICS["log_anomaly_score"] = 0.58
        CURRENT_METRICS["k8s_event_count"] = 2.0

    elif scenario == "traffic_surge":
        CURRENT_METRICS["latency_p95_ms"] = 165.0
        CURRENT_METRICS["error_rate_percent"] = 14.0
        CURRENT_METRICS["cpu_usage_percent"] = 88.0
        CURRENT_METRICS["memory_usage_percent"] = 63.0
        CURRENT_METRICS["affected_services_count"] = 4.0
        CURRENT_METRICS["alert_count"] = 4.0
        CURRENT_METRICS["log_anomaly_score"] = 0.49
        CURRENT_METRICS["k8s_event_count"] = 1.0

    apply_runtime_modifiers()
    return CURRENT_METRICS


def render_metrics() -> str:
    service = CURRENT_METRICS["service"]
    lines = [
        f'aiops_service_info{{service="{service}"}} 1',
        f'aiops_jvm_heap_usage_percent{{service="{service}"}} {CURRENT_METRICS["jvm_heap_usage_percent"]}',
        f'aiops_latency_p95_ms{{service="{service}"}} {CURRENT_METRICS["latency_p95_ms"]}',
        f'aiops_error_rate_percent{{service="{service}"}} {CURRENT_METRICS["error_rate_percent"]}',
        f'aiops_restart_count{{service="{service}"}} {CURRENT_METRICS["restart_count"]}',
        f'aiops_cpu_usage_percent{{service="{service}"}} {CURRENT_METRICS["cpu_usage_percent"]}',
        f'aiops_memory_usage_percent{{service="{service}"}} {CURRENT_METRICS["memory_usage_percent"]}',
        f'aiops_affected_services_count{{service="{service}"}} {CURRENT_METRICS["affected_services_count"]}',
        f'aiops_alert_count{{service="{service}"}} {CURRENT_METRICS["alert_count"]}',
        f'aiops_log_anomaly_score{{service="{service}"}} {CURRENT_METRICS["log_anomaly_score"]}',
        f'aiops_k8s_event_count{{service="{service}"}} {CURRENT_METRICS["k8s_event_count"]}',
        f'aiops_critical_service_flag{{service="{service}"}} {CURRENT_METRICS["critical_service_flag"]}',
    ]
    return "\n".join(lines) + "\n"


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": CURRENT_METRICS["service"],
        "last_action": PSEUDO_PROD_RUNTIME_STATE["last_action"],
    }


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return render_metrics()


@app.post("/chaos/apply")
def apply_chaos(request: ChaosRequest):
    metrics_after = set_scenario_metrics(request.scenario)
    return {
        "status": "ok",
        "scenario": request.scenario,
        "service": CURRENT_METRICS["service"],
        "metrics": metrics_after,
    }


@app.post("/remediation/execute")
def execute_remediation(request: RemediationRequest):
    action = request.action

    if action == "enable_degraded_mode":
        PSEUDO_PROD_RUNTIME_STATE["degraded_mode"] = True
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        apply_runtime_modifiers()
        return {"status": "ok", "action": action, "effect": "degraded mode enabled"}

    if action == "scale_out_workers":
        PSEUDO_PROD_RUNTIME_STATE["worker_scale"] += 1
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        apply_runtime_modifiers()
        return {"status": "ok", "action": action, "effect": "worker scale increased"}

    if action == "enable_memory_protection":
        PSEUDO_PROD_RUNTIME_STATE["memory_protection"] = True
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        apply_runtime_modifiers()
        return {"status": "ok", "action": action, "effect": "memory protection enabled"}

    if action == "restart_service_simulation":
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        apply_runtime_modifiers()
        return {"status": "ok", "action": action, "effect": "service restart simulated"}

    if action == "reduce_concurrency":
        PSEUDO_PROD_RUNTIME_STATE["concurrency_limit"] = max(
            10, PSEUDO_PROD_RUNTIME_STATE["concurrency_limit"] - 20
        )
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        apply_runtime_modifiers()
        return {"status": "ok", "action": action, "effect": "concurrency reduced"}

    return {"status": "error", "detail": f"unsupported action: {action}"}
