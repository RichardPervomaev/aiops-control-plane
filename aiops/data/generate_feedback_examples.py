import json
from pathlib import Path

import requests


LIVE_EVENTS_PATH = Path("/home/mluser/ml-platform/aiops/data/live_incident_events.jsonl")
FEEDBACK_API_URL = "http://localhost:8004/aiops/incidents/feedback"


def choose_actual_label(predicted: str) -> str:
    """
    Для демо: часть оставляем как есть, часть специально меняем,
    чтобы показать feedback-driven retraining.
    """
    if predicted == "critical":
        return "critical"
    if predicted == "high":
        return "high"
    if predicted == "medium":
        return "high"
    if predicted == "low":
        return "medium"
    return predicted


def main():
    if not LIVE_EVENTS_PATH.exists():
        print(f"Live events file not found: {LIVE_EVENTS_PATH}")
        return

    with open(LIVE_EVENTS_PATH, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]

    if not lines:
        print("No live events found.")
        return

    print(f"Found {len(lines)} live incident events.\n")

    for idx, line in enumerate(lines[-10:], start=1):
        obj = json.loads(line)

        predicted = obj["severity_label_predicted"]
        actual = choose_actual_label(predicted)

        payload = {
            "fault_type": obj["fault_type"],
            "target_service": obj["target_service"],
            "critical_service_flag": obj["critical_service_flag"],
            "affected_services_count": obj["affected_services_count"],
            "latency_p95_delta": obj["latency_p95_delta"],
            "error_rate_delta": obj["error_rate_delta"],
            "restart_count": obj["restart_count"],
            "cpu_usage_delta": obj["cpu_usage_delta"],
            "memory_usage_delta": obj["memory_usage_delta"],
            "alert_count": obj["alert_count"],
            "log_anomaly_score": obj["log_anomaly_score"],
            "k8s_event_count": obj["k8s_event_count"],
            "predicted_severity_label": predicted,
            "actual_severity_label": actual,
            "operator_note": f"demo feedback record #{idx}",
            "was_useful": True,
        }

        response = requests.post(FEEDBACK_API_URL, json=payload, timeout=10)
        print("=" * 80)
        print("REQUEST:")
        print(payload)
        print("STATUS:", response.status_code)
        print("RESPONSE:", response.text)


if __name__ == "__main__":
    main()
