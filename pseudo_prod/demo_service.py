from __future__ import annotations

import os
import random
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel


app = FastAPI(title="Pseudo Prod Demo Service", version="1.0.0")

SERVICE_NAME = os.getenv("DEMO_SERVICE_NAME", "checkout")
SERVICE_TIER = os.getenv("DEMO_SERVICE_TIER", "critical")

STATE: dict[str, Any] = {
    "fault_type": "normal",
    "intensity": 0.0,
    "created_at": None,
    "request_count": 0,
    "error_count": 0,
    "restart_count": 0,
    "latency_samples_ms": [],
    "cpu_usage_delta": 5.0,
    "memory_usage_delta": 8.0,
    "jvm_heap_percent": 42.0,
    "log_anomaly_score": 0.05,
    "k8s_event_count": 0,
    "affected_services_count": 1,
}


class ChaosRequest(BaseModel):
    fault_type: str
    intensity: float = 0.5


class RestartRequest(BaseModel):
    count: int = 1


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def clamp(v: float, low: float, high: float) -> float:
    return max(low, min(high, v))


def apply_fault_profile() -> None:
    fault = STATE["fault_type"]
    intensity = float(STATE["intensity"])

    base_cpu = 5.0
    base_mem = 8.0
    base_heap = 42.0
    base_log = 0.05
    base_events = 0

    cpu = base_cpu
    mem = base_mem
    heap = base_heap
    log_score = base_log
    k8s_events = base_events
    extra_errors = 0
    latency_boost = 0.0
    affected = 1

    if fault == "normal":
        pass
    elif fault == "jvm_heap":
        mem += 35 * intensity
        heap += 50 * intensity
        log_score += 0.25 * intensity
        latency_boost += 40 * intensity
        affected = 1
    elif fault == "cpu_spike":
        cpu += 70 * intensity
        heap += 8 * intensity
        latency_boost += 80 * intensity
        log_score += 0.15 * intensity
        affected = 1
    elif fault == "dependency_timeout":
        latency_boost += 220 * intensity
        extra_errors += int(12 * intensity)
        log_score += 0.45 * intensity
        k8s_events += int(3 * intensity)
        affected = 3
    elif fault == "network_latency":
        latency_boost += 160 * intensity
        extra_errors += int(5 * intensity)
        log_score += 0.20 * intensity
        affected = 2
    elif fault == "packet_loss":
        latency_boost += 210 * intensity
        extra_errors += int(8 * intensity)
        log_score += 0.35 * intensity
        affected = 3
    elif fault == "restart_loop":
        cpu += 20 * intensity
        mem += 15 * intensity
        latency_boost += 120 * intensity
        extra_errors += int(15 * intensity)
        log_score += 0.50 * intensity
        k8s_events += int(6 * intensity)
        affected = 2
    elif fault == "memory_pressure":
        mem += 50 * intensity
        heap += 25 * intensity
        latency_boost += 60 * intensity
        log_score += 0.18 * intensity
        affected = 1
    elif fault == "traffic_surge":
        cpu += 40 * intensity
        mem += 18 * intensity
        latency_boost += 110 * intensity
        extra_errors += int(4 * intensity)
        log_score += 0.12 * intensity
        affected = 2
    elif fault == "pod_kill":
        STATE["restart_count"] += 1
        k8s_events += 4
        extra_errors += 6
        latency_boost += 70 * intensity
        log_score += 0.30 * intensity
        affected = 2

    STATE["cpu_usage_delta"] = clamp(cpu, 0, 100)
    STATE["memory_usage_delta"] = clamp(mem, 0, 100)
    STATE["jvm_heap_percent"] = clamp(heap, 0, 100)
    STATE["log_anomaly_score"] = clamp(log_score, 0, 1)
    STATE["k8s_event_count"] = max(0, k8s_events)
    STATE["affected_services_count"] = max(1, affected)

    if extra_errors > 0:
        STATE["error_count"] += extra_errors

    response_latency = max(5.0, 20.0 + latency_boost + random.uniform(-5, 12))
    STATE["latency_samples_ms"].append(response_latency)
    if len(STATE["latency_samples_ms"]) > 200:
        STATE["latency_samples_ms"] = STATE["latency_samples_ms"][-200:]


@app.get("/health")
def health() -> dict[str, Any]:
    apply_fault_profile()

    healthy = True
    if STATE["fault_type"] in {"restart_loop", "pod_kill"} and STATE["intensity"] >= 0.7:
        healthy = False

    return {
        "status": "healthy" if healthy else "degraded",
        "service": SERVICE_NAME,
        "tier": SERVICE_TIER,
        "timestamp": now_utc(),
    }


@app.get("/work")
def work() -> dict[str, Any]:
    apply_fault_profile()
    STATE["request_count"] += 1

    latency_ms = STATE["latency_samples_ms"][-1] if STATE["latency_samples_ms"] else 20.0
    should_fail = False

    if STATE["fault_type"] in {"dependency_timeout", "packet_loss", "restart_loop"}:
        should_fail = random.random() < min(0.95, 0.15 + STATE["intensity"] * 0.65)
    elif STATE["fault_type"] in {"network_latency", "traffic_surge"}:
        should_fail = random.random() < min(0.80, 0.05 + STATE["intensity"] * 0.35)

    time.sleep(min(latency_ms / 1000.0, 1.5))

    if should_fail:
        STATE["error_count"] += 1
        return {
            "ok": False,
            "service": SERVICE_NAME,
            "latency_ms": latency_ms,
            "fault_type": STATE["fault_type"],
            "timestamp": now_utc(),
        }

    return {
        "ok": True,
        "service": SERVICE_NAME,
        "latency_ms": latency_ms,
        "fault_type": STATE["fault_type"],
        "timestamp": now_utc(),
    }


@app.get("/metrics")
def metrics() -> dict[str, Any]:
    apply_fault_profile()

    samples = STATE["latency_samples_ms"][-50:] or [20.0]
    sorted_samples = sorted(samples)
    idx = int(0.95 * (len(sorted_samples) - 1))
    p95 = sorted_samples[idx]

    error_rate = 0.0
    if STATE["request_count"] > 0:
        error_rate = 100.0 * STATE["error_count"] / STATE["request_count"]

    return {
        "service": SERVICE_NAME,
        "tier": SERVICE_TIER,
        "timestamp": now_utc(),
        "fault_type": STATE["fault_type"],
        "intensity": STATE["intensity"],
        "request_count": STATE["request_count"],
        "error_count": STATE["error_count"],
        "error_rate_percent": round(error_rate, 4),
        "latency_p95_ms": round(p95, 4),
        "cpu_usage_delta": round(float(STATE["cpu_usage_delta"]), 4),
        "memory_usage_delta": round(float(STATE["memory_usage_delta"]), 4),
        "jvm_heap_percent": round(float(STATE["jvm_heap_percent"]), 4),
        "restart_count": int(STATE["restart_count"]),
        "log_anomaly_score": round(float(STATE["log_anomaly_score"]), 4),
        "k8s_event_count": int(STATE["k8s_event_count"]),
        "affected_services_count": int(STATE["affected_services_count"]),
    }


@app.post("/chaos/apply")
def apply_chaos(req: ChaosRequest) -> dict[str, Any]:
    STATE["fault_type"] = req.fault_type
    STATE["intensity"] = clamp(req.intensity, 0.0, 1.0)
    STATE["created_at"] = now_utc()

    return {
        "status": "applied",
        "service": SERVICE_NAME,
        "fault_type": STATE["fault_type"],
        "intensity": STATE["intensity"],
        "timestamp": STATE["created_at"],
    }


@app.post("/chaos/reset")
def reset_chaos() -> dict[str, Any]:
    STATE["fault_type"] = "normal"
    STATE["intensity"] = 0.0
    STATE["created_at"] = now_utc()
    STATE["cpu_usage_delta"] = 5.0
    STATE["memory_usage_delta"] = 8.0
    STATE["jvm_heap_percent"] = 42.0
    STATE["log_anomaly_score"] = 0.05
    STATE["k8s_event_count"] = 0
    STATE["affected_services_count"] = 1

    return {
        "status": "reset",
        "service": SERVICE_NAME,
        "timestamp": STATE["created_at"],
    }


@app.post("/ops/restart")
def restart_service(req: RestartRequest) -> dict[str, Any]:
    STATE["restart_count"] += max(0, req.count)
    STATE["k8s_event_count"] += max(0, req.count)

    return {
        "status": "recorded",
        "service": SERVICE_NAME,
        "restart_count": STATE["restart_count"],
        "k8s_event_count": STATE["k8s_event_count"],
        "timestamp": now_utc(),
    }


@app.get("/state")
def state() -> dict[str, Any]:
    return {
        "service": SERVICE_NAME,
        "tier": SERVICE_TIER,
        "timestamp": now_utc(),
        "state": STATE,
    }
