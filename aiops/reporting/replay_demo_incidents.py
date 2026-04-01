from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import requests


API_URL = "http://localhost:8004/aiops/incidents/score"
OUTPUT_DIR = Path("/home/mluser/ml-platform/aiops/reporting")
SUMMARY_PATH = OUTPUT_DIR / "replay_summary.json"


DEMO_INCIDENTS = [
    {
        "fault_type": "dependency_timeout",
        "target_service": "payment",
        "critical_service_flag": 1,
        "affected_services_count": 3,
        "latency_p95_delta": 220,
        "error_rate_delta": 48,
        "restart_count": 2,
        "cpu_usage_delta": 30,
        "memory_usage_delta": 15,
        "alert_count": 4,
        "log_anomaly_score": 0.82,
        "k8s_event_count": 6,
    },
    {
        "fault_type": "network_latency",
        "target_service": "checkout",
        "critical_service_flag": 1,
        "affected_services_count": 2,
        "latency_p95_delta": 180,
        "error_rate_delta": 28,
        "restart_count": 0,
        "cpu_usage_delta": 12,
        "memory_usage_delta": 10,
        "alert_count": 3,
        "log_anomaly_score": 0.61,
        "k8s_event_count": 3,
    },
    {
        "fault_type": "packet_loss",
        "target_service": "payment",
        "critical_service_flag": 1,
        "affected_services_count": 4,
        "latency_p95_delta": 260,
        "error_rate_delta": 52,
        "restart_count": 1,
        "cpu_usage_delta": 8,
        "memory_usage_delta": 7,
        "alert_count": 5,
        "log_anomaly_score": 0.78,
        "k8s_event_count": 4,
    },
    {
        "fault_type": "cpu_spike",
        "target_service": "cart",
        "critical_service_flag": 0,
        "affected_services_count": 1,
        "latency_p95_delta": 44,
        "error_rate_delta": 16,
        "restart_count": 0,
        "cpu_usage_delta": 72,
        "memory_usage_delta": 18,
        "alert_count": 2,
        "log_anomaly_score": 0.37,
        "k8s_event_count": 1,
    },
    {
        "fault_type": "memory_pressure",
        "target_service": "inventory",
        "critical_service_flag": 0,
        "affected_services_count": 1,
        "latency_p95_delta": 58,
        "error_rate_delta": 19,
        "restart_count": 1,
        "cpu_usage_delta": 11,
        "memory_usage_delta": 67,
        "alert_count": 2,
        "log_anomaly_score": 0.49,
        "k8s_event_count": 2,
    },
    {
        "fault_type": "restart_loop",
        "target_service": "recommendation",
        "critical_service_flag": 0,
        "affected_services_count": 2,
        "latency_p95_delta": 96,
        "error_rate_delta": 34,
        "restart_count": 8,
        "cpu_usage_delta": 9,
        "memory_usage_delta": 13,
        "alert_count": 4,
        "log_anomaly_score": 0.74,
        "k8s_event_count": 8,
    },
    {
        "fault_type": "pod_kill",
        "target_service": "checkout",
        "critical_service_flag": 0,
        "affected_services_count": 1,
        "latency_p95_delta": 68,
        "error_rate_delta": 22,
        "restart_count": 3,
        "cpu_usage_delta": 6,
        "memory_usage_delta": 9,
        "alert_count": 2,
        "log_anomaly_score": 0.56,
        "k8s_event_count": 5,
    },
    {
        "fault_type": "traffic_surge",
        "target_service": "checkout",
        "critical_service_flag": 1,
        "affected_services_count": 3,
        "latency_p95_delta": 155,
        "error_rate_delta": 21,
        "restart_count": 0,
        "cpu_usage_delta": 58,
        "memory_usage_delta": 29,
        "alert_count": 5,
        "log_anomaly_score": 0.47,
        "k8s_event_count": 2,
    },
    {
        "fault_type": "network_latency",
        "target_service": "inventory",
        "critical_service_flag": 0,
        "affected_services_count": 1,
        "latency_p95_delta": 37,
        "error_rate_delta": 8,
        "restart_count": 0,
        "cpu_usage_delta": 4,
        "memory_usage_delta": 5,
        "alert_count": 1,
        "log_anomaly_score": 0.21,
        "k8s_event_count": 0,
    },
    {
        "fault_type": "dependency_timeout",
        "target_service": "auth",
        "critical_service_flag": 1,
        "affected_services_count": 2,
        "latency_p95_delta": 132,
        "error_rate_delta": 24,
        "restart_count": 1,
        "cpu_usage_delta": 10,
        "memory_usage_delta": 8,
        "alert_count": 3,
        "log_anomaly_score": 0.63,
        "k8s_event_count": 2,
    },
]


def score_incident(payload: dict) -> dict:
    response = requests.post(API_URL, json=payload, timeout=30)
    if not response.ok:
        raise RuntimeError(
            f"HTTP {response.status_code} for payload={payload}\nResponse: {response.text}"
        )
    return response.json()


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    severity_counter = Counter()
    oncall_counter = Counter()
    results = []
    failed = []

    print(f"Sending {len(DEMO_INCIDENTS)} demo incidents to {API_URL}\n")

    for idx, incident in enumerate(DEMO_INCIDENTS, start=1):
        try:
            result = score_incident(incident)

            severity = result.get("severity_label", "unknown")
            oncall = bool(result.get("page_oncall", False))

            severity_counter[severity] += 1
            oncall_counter["true" if oncall else "false"] += 1

            results.append(
                {
                    "request": incident,
                    "response": result,
                }
            )

            print(
                f"[{idx}/{len(DEMO_INCIDENTS)}] "
                f"{incident['fault_type']} -> {incident['target_service']} "
                f"=> severity={severity}, confidence={result.get('confidence')}"
            )

        except Exception as e:
            failed.append(
                {
                    "index": idx,
                    "request": incident,
                    "error": str(e),
                }
            )
            print(
                f"[{idx}/{len(DEMO_INCIDENTS)}] "
                f"{incident['fault_type']} -> {incident['target_service']} "
                f"=> FAILED: {e}"
            )

    summary = {
        "total_sent": len(DEMO_INCIDENTS),
        "successful": len(results),
        "failed": len(failed),
        "severity_distribution": dict(severity_counter),
        "page_oncall_distribution": dict(oncall_counter),
        "results": results,
        "failed_requests": failed,
    }

    SUMMARY_PATH.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\nReplay finished.")
    print("Successful:", len(results))
    print("Failed:", len(failed))
    print("Severity distribution:", dict(severity_counter))
    print("On-call distribution:", dict(oncall_counter))
    print("Summary path:", SUMMARY_PATH)


if __name__ == "__main__":
    main()
