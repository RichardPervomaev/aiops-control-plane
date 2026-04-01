from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from threading import Lock
from typing import Dict, Any
from datetime import datetime, timezone

app = FastAPI(title="AIOps Pseudo-Prod Demo Service")

state_lock = Lock()

DEFAULT_STATE: Dict[str, Any] = {
    "service_name": "checkout",
    "jvm_heap_usage_percent": 42.0,
    "latency_p95_ms": 30.0,
    "error_rate_percent": 0.0,
    "restart_count": 0,
    "cpu_usage_percent": 25.0,
    "memory_usage_percent": 40.0,
    "affected_services_count": 1,
    "alert_count": 0,
    "log_anomaly_score": 0.05,
    "k8s_event_count": 0,
    "critical_service_flag": 1,
    "fault_type": "normal",
    "updated_at": datetime.now(timezone.utc).isoformat(),
}

service_state: Dict[str, Any] = DEFAULT_STATE.copy()


class ChaosRequest(BaseModel):
    scenario: str


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def set_state(new_values: dict) -> None:
    with state_lock:
        service_state.update(new_values)
        service_state["updated_at"] = utc_now()


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": service_state["service_name"],
        "updated_at": service_state["updated_at"],
    }


@app.get("/state")
def get_state():
    with state_lock:
        return dict(service_state)


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    with state_lock:
        s = dict(service_state)

    lines = [
        f'aiops_service_info{{service="{s["service_name"]}"}} 1',
        f'aiops_jvm_heap_usage_percent{{service="{s["service_name"]}"}} {s["jvm_heap_usage_percent"]}',
        f'aiops_latency_p95_ms{{service="{s["service_name"]}"}} {s["latency_p95_ms"]}',
        f'aiops_error_rate_percent{{service="{s["service_name"]}"}} {s["error_rate_percent"]}',
        f'aiops_restart_count{{service="{s["service_name"]}"}} {s["restart_count"]}',
        f'aiops_cpu_usage_percent{{service="{s["service_name"]}"}} {s["cpu_usage_percent"]}',
        f'aiops_memory_usage_percent{{service="{s["service_name"]}"}} {s["memory_usage_percent"]}',
        f'aiops_affected_services_count{{service="{s["service_name"]}"}} {s["affected_services_count"]}',
        f'aiops_alert_count{{service="{s["service_name"]}"}} {s["alert_count"]}',
        f'aiops_log_anomaly_score{{service="{s["service_name"]}"}} {s["log_anomaly_score"]}',
        f'aiops_k8s_event_count{{service="{s["service_name"]}"}} {s["k8s_event_count"]}',
        f'aiops_critical_service_flag{{service="{s["service_name"]}"}} {s["critical_service_flag"]}',
    ]
    return "\n".join(lines) + "\n"


@app.post("/chaos/apply")
def apply_chaos(req: ChaosRequest):
    scenario = req.scenario.strip().lower()

    if scenario == "reset":
        set_state(DEFAULT_STATE.copy())
        return {"status": "ok", "scenario": scenario, "state": dict(service_state)}

    if scenario == "jvm_heap_spike":
        set_state({
            "fault_type": "memory_pressure",
            "jvm_heap_usage_percent": 98.0,
            "latency_p95_ms": 180.0,
            "error_rate_percent": 8.0,
            "restart_count": 1,
            "cpu_usage_percent": 60.0,
            "memory_usage_percent": 91.0,
            "affected_services_count": 2,
            "alert_count": 3,
            "log_anomaly_score": 0.72,
            "k8s_event_count": 2,
        })
    elif scenario == "dependency_timeout":
        set_state({
            "fault_type": "dependency_timeout",
            "jvm_heap_usage_percent": 65.0,
            "latency_p95_ms": 220.0,
            "error_rate_percent": 48.0,
            "restart_count": 2,
            "cpu_usage_percent": 30.0,
            "memory_usage_percent": 15.0,
            "affected_services_count": 3,
            "alert_count": 4,
            "log_anomaly_score": 0.82,
            "k8s_event_count": 6,
        })
    elif scenario == "packet_loss":
        set_state({
            "fault_type": "packet_loss",
            "jvm_heap_usage_percent": 55.0,
            "latency_p95_ms": 260.0,
            "error_rate_percent": 28.0,
            "restart_count": 1,
            "cpu_usage_percent": 35.0,
            "memory_usage_percent": 37.0,
            "affected_services_count": 3,
            "alert_count": 5,
            "log_anomaly_score": 0.77,
            "k8s_event_count": 5,
        })
    elif scenario == "cpu_spike":
        set_state({
            "fault_type": "cpu_spike",
            "jvm_heap_usage_percent": 58.0,
            "latency_p95_ms": 75.0,
            "error_rate_percent": 2.0,
            "restart_count": 0,
            "cpu_usage_percent": 96.0,
            "memory_usage_percent": 55.0,
            "affected_services_count": 1,
            "alert_count": 1,
            "log_anomaly_score": 0.30,
            "k8s_event_count": 0,
        })
    elif scenario == "restart_loop":
        set_state({
            "fault_type": "restart_loop",
            "jvm_heap_usage_percent": 70.0,
            "latency_p95_ms": 140.0,
            "error_rate_percent": 18.0,
            "restart_count": 6,
            "cpu_usage_percent": 72.0,
            "memory_usage_percent": 68.0,
            "affected_services_count": 2,
            "alert_count": 5,
            "log_anomaly_score": 0.86,
            "k8s_event_count": 8,
        })
    elif scenario == "network_latency":
        set_state({
            "fault_type": "network_latency",
            "jvm_heap_usage_percent": 50.0,
            "latency_p95_ms": 240.0,
            "error_rate_percent": 12.0,
            "restart_count": 0,
            "cpu_usage_percent": 40.0,
            "memory_usage_percent": 42.0,
            "affected_services_count": 2,
            "alert_count": 3,
            "log_anomaly_score": 0.61,
            "k8s_event_count": 2,
        })
    elif scenario == "traffic_surge":
        set_state({
            "fault_type": "traffic_surge",
            "jvm_heap_usage_percent": 66.0,
            "latency_p95_ms": 210.0,
            "error_rate_percent": 10.0,
            "restart_count": 0,
            "cpu_usage_percent": 85.0,
            "memory_usage_percent": 70.0,
            "affected_services_count": 2,
            "alert_count": 4,
            "log_anomaly_score": 0.68,
            "k8s_event_count": 1,
        })
    else:
        return {"status": "error", "message": f"Unknown scenario: {scenario}"}

    return {"status": "ok", "scenario": scenario, "state": dict(service_state)}
