import random
import time

import requests


API_URL = "http://localhost:8004/aiops/incidents/score"

SERVICES = [
    "frontend",
    "checkout",
    "payment",
    "cart",
    "recommendation",
    "inventory",
    "auth",
    "db",
]

FAULT_TYPES = [
    "pod_kill",
    "cpu_spike",
    "memory_pressure",
    "network_latency",
    "packet_loss",
    "dependency_timeout",
    "traffic_surge",
    "restart_loop",
]

CRITICAL_SERVICES = {"checkout", "payment", "auth", "db"}


def randf(a: float, b: float) -> float:
    return round(random.uniform(a, b), 2)


def randi(a: int, b: int) -> int:
    return random.randint(a, b)


def generate_payload() -> dict:
    fault_type = random.choice(FAULT_TYPES)
    target_service = random.choice(SERVICES)
    critical_flag = 1 if target_service in CRITICAL_SERVICES else 0

    base = {
        "fault_type": fault_type,
        "target_service": target_service,
        "critical_service_flag": critical_flag,
        "affected_services_count": randi(1, 5),
        "latency_p95_delta": randf(20, 300),
        "error_rate_delta": randf(1, 70),
        "restart_count": randi(0, 10),
        "cpu_usage_delta": randf(0, 95),
        "memory_usage_delta": randf(0, 95),
        "alert_count": randi(1, 6),
        "log_anomaly_score": randf(0.1, 0.95),
        "k8s_event_count": randi(0, 15),
    }

    if fault_type == "dependency_timeout":
        base["latency_p95_delta"] = randf(120, 400)
        base["error_rate_delta"] = randf(20, 70)
        base["log_anomaly_score"] = randf(0.5, 0.95)

    elif fault_type == "restart_loop":
        base["restart_count"] = randi(4, 12)
        base["k8s_event_count"] = randi(6, 15)
        base["error_rate_delta"] = randf(25, 80)

    elif fault_type == "cpu_spike":
        base["cpu_usage_delta"] = randf(45, 95)

    elif fault_type == "memory_pressure":
        base["memory_usage_delta"] = randf(50, 95)

    elif fault_type in {"network_latency", "packet_loss"}:
        base["affected_services_count"] = randi(2, 5)
        base["latency_p95_delta"] = randf(100, 350)

    elif fault_type == "traffic_surge":
        base["cpu_usage_delta"] = randf(35, 95)
        base["latency_p95_delta"] = randf(80, 260)

    elif fault_type == "pod_kill":
        base["restart_count"] = randi(1, 6)
        base["k8s_event_count"] = randi(3, 10)

    return base


def main():
    print("Starting live incident traffic generator...")
    print(f"Target API: {API_URL}")
    print("Press Ctrl+C to stop.\n")

    while True:
        payload = generate_payload()

        try:
            response = requests.post(API_URL, json=payload, timeout=10)
            print("=" * 80)
            print("REQUEST PAYLOAD:")
            print(payload)
            print("\nSTATUS:", response.status_code)
            print("RESPONSE:")
            try:
                print(response.json())
            except Exception:
                print(response.text)
        except Exception as e:
            print("=" * 80)
            print("REQUEST FAILED:")
            print(payload)
            print("ERROR:", e)

        time.sleep(2)


if __name__ == "__main__":
    main()
