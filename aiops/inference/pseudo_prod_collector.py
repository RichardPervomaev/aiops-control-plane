import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

import requests


METRICS_URL = os.getenv("PSEUDO_PROD_METRICS_URL", "http://pseudo-prod-service:8010/metrics")
SCORING_URL = os.getenv("AIOPS_SCORING_URL", "http://ml-api:8000/aiops/incidents/score")
POLL_INTERVAL_SEC = int(os.getenv("PSEUDO_PROD_POLL_INTERVAL_SEC", "5"))
REQUEST_TIMEOUT_SEC = int(os.getenv("PSEUDO_PROD_REQUEST_TIMEOUT_SEC", "10"))

STATE_LOG_PATH = Path(
    os.getenv(
        "PSEUDO_PROD_COLLECTOR_LOG",
        "/tmp/pseudo_prod_collector_events.jsonl",
    )
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_prometheus_metrics(text: str) -> Dict[str, float]:
    metrics: Dict[str, float] = {}

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        try:
            left, right = line.rsplit(" ", 1)
            metric_name = left.split("{", 1)[0]
            metric_value = float(right.strip())
            metrics[metric_name] = metric_value
        except Exception:
            continue

    return metrics


def determine_fault_type(metrics: Dict[str, float]) -> str:
    heap = metrics.get("aiops_jvm_heap_usage_percent", 0.0)
    latency = metrics.get("aiops_latency_p95_ms", 0.0)
    error_rate = metrics.get("aiops_error_rate_percent", 0.0)
    restart_count = metrics.get("aiops_restart_count", 0.0)
    cpu = metrics.get("aiops_cpu_usage_percent", 0.0)
    memory = metrics.get("aiops_memory_usage_percent", 0.0)
    k8s_events = metrics.get("aiops_k8s_event_count", 0.0)

    if restart_count >= 5:
        return "restart_loop"
    if heap >= 95 or memory >= 90:
        return "memory_pressure"
    if error_rate >= 35 and latency >= 180:
        return "dependency_timeout"
    if latency >= 240 and error_rate >= 20:
        return "packet_loss"
    if latency >= 200:
        return "network_latency"
    if cpu >= 90:
        return "cpu_spike"
    if k8s_events >= 5 and restart_count >= 1:
        return "restart_loop"

    return "traffic_surge"


def should_trigger_incident(metrics: Dict[str, float]) -> bool:
    heap = metrics.get("aiops_jvm_heap_usage_percent", 0.0)
    latency = metrics.get("aiops_latency_p95_ms", 0.0)
    error_rate = metrics.get("aiops_error_rate_percent", 0.0)
    restart_count = metrics.get("aiops_restart_count", 0.0)
    cpu = metrics.get("aiops_cpu_usage_percent", 0.0)
    memory = metrics.get("aiops_memory_usage_percent", 0.0)
    alerts = metrics.get("aiops_alert_count", 0.0)
    anomaly = metrics.get("aiops_log_anomaly_score", 0.0)
    k8s_events = metrics.get("aiops_k8s_event_count", 0.0)

    return any([
        heap >= 90,
        latency >= 120,
        error_rate >= 5,
        restart_count >= 1,
        cpu >= 90,
        memory >= 85,
        alerts >= 2,
        anomaly >= 0.5,
        k8s_events >= 2,
    ])


def build_incident(metrics: Dict[str, float], fault_type: str) -> Dict:
    return {
        "fault_type": fault_type,
        "target_service": "checkout",
        "critical_service_flag": int(metrics.get("aiops_critical_service_flag", 1)),
        "affected_services_count": int(metrics.get("aiops_affected_services_count", 1)),
        "latency_p95_delta": float(metrics.get("aiops_latency_p95_ms", 0.0)),
        "error_rate_delta": float(metrics.get("aiops_error_rate_percent", 0.0)),
        "restart_count": int(metrics.get("aiops_restart_count", 0)),
        "cpu_usage_delta": float(metrics.get("aiops_cpu_usage_percent", 0.0)),
        "memory_usage_delta": float(metrics.get("aiops_memory_usage_percent", 0.0)),
        "alert_count": int(metrics.get("aiops_alert_count", 0)),
        "log_anomaly_score": float(metrics.get("aiops_log_anomaly_score", 0.0)),
        "k8s_event_count": int(metrics.get("aiops_k8s_event_count", 0)),
    }


def write_event(event: Dict) -> None:
    STATE_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with STATE_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def fetch_metrics() -> Optional[Dict[str, float]]:
    try:
        response = requests.get(METRICS_URL, timeout=REQUEST_TIMEOUT_SEC)
        response.raise_for_status()
        return parse_prometheus_metrics(response.text)
    except Exception as exc:
        print(f"[{utc_now()}] failed to fetch metrics: {exc}")
        return None


def score_incident(incident: Dict) -> Optional[Dict]:
    try:
        response = requests.post(
            SCORING_URL,
            json=incident,
            timeout=REQUEST_TIMEOUT_SEC,
        )
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        print(f"[{utc_now()}] failed to score incident: {exc}")
        print(f"[{utc_now()}] incident payload: {incident}")
        return None


def main() -> None:
    print(f"[{utc_now()}] pseudo-prod collector started")
    print(f"Polling metrics from: {METRICS_URL}")
    print(f"Sending incidents to: {SCORING_URL}")
    print(f"Collector event log: {STATE_LOG_PATH}")

    last_signature = None

    while True:
        metrics = fetch_metrics()
        if metrics is None:
            time.sleep(POLL_INTERVAL_SEC)
            continue

        heap = metrics.get("aiops_jvm_heap_usage_percent", 0.0)
        latency = metrics.get("aiops_latency_p95_ms", 0.0)
        error_rate = metrics.get("aiops_error_rate_percent", 0.0)

        fault_type = determine_fault_type(metrics)

        if not should_trigger_incident(metrics):
            print(
                f"[{utc_now()}] service=checkout normal "
                f"(latency_p95={latency}, error_rate={error_rate}, heap={heap})"
            )
            time.sleep(POLL_INTERVAL_SEC)
            continue

        incident = build_incident(metrics, fault_type)

        signature = (
            incident["fault_type"],
            incident["target_service"],
            incident["affected_services_count"],
            incident["latency_p95_delta"],
            incident["error_rate_delta"],
            incident["restart_count"],
            incident["cpu_usage_delta"],
            incident["memory_usage_delta"],
            incident["alert_count"],
            incident["log_anomaly_score"],
            incident["k8s_event_count"],
        )

        if signature == last_signature:
            print(f"[{utc_now()}] same incident signature detected, skipping duplicate send")
            time.sleep(POLL_INTERVAL_SEC)
            continue

        result = score_incident(incident)
        if result:
            event = {
                "timestamp": utc_now(),
                "source": "pseudo_prod_collector",
                "incident": incident,
                "model_result": result,
            }
            write_event(event)

            print(
                f"[{utc_now()}] incident sent: "
                f"fault_type={incident['fault_type']} "
                f"service={incident['target_service']} "
                f"severity={result.get('severity_label')} "
                f"confidence={result.get('confidence')}"
            )

            last_signature = signature

        time.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    main()
