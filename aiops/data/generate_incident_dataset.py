import argparse
import random
import uuid
from pathlib import Path

import pandas as pd

from aiops.contracts.model_contract import FAULT_TYPE_ORDER, TARGET_SERVICE_ORDER
from aiops.utils.paths import project_root


SERVICES = TARGET_SERVICE_ORDER
CRITICAL_SERVICES = {"checkout", "payment", "auth", "gateway"}
FAULT_TYPES = FAULT_TYPE_ORDER


def rand_float(low: float, high: float) -> float:
    return round(random.uniform(low, high), 2)


def rand_int(low: int, high: int) -> int:
    return random.randint(low, high)


def generate_features_for_fault(fault_type: str) -> dict:
    if fault_type == "cpu_spike":
        return {"affected_services_count": rand_int(1, 2), "latency_p95_delta": rand_float(40, 180), "error_rate_delta": rand_float(5, 30), "restart_count": rand_int(0, 2), "cpu_usage_delta": rand_float(35, 95), "memory_usage_delta": rand_float(0, 20), "alert_count": rand_int(1, 3), "log_anomaly_score": rand_float(0.2, 0.6), "k8s_event_count": rand_int(0, 4)}
    if fault_type == "dependency_timeout":
        return {"affected_services_count": rand_int(2, 5), "latency_p95_delta": rand_float(100, 400), "error_rate_delta": rand_float(20, 70), "restart_count": rand_int(0, 2), "cpu_usage_delta": rand_float(0, 15), "memory_usage_delta": rand_float(0, 15), "alert_count": rand_int(2, 6), "log_anomaly_score": rand_float(0.45, 0.9), "k8s_event_count": rand_int(1, 4)}
    if fault_type == "jvm_heap_spike":
        return {"affected_services_count": rand_int(1, 3), "latency_p95_delta": rand_float(30, 150), "error_rate_delta": rand_float(10, 40), "restart_count": rand_int(0, 3), "cpu_usage_delta": rand_float(0, 20), "memory_usage_delta": rand_float(55, 95), "alert_count": rand_int(1, 4), "log_anomaly_score": rand_float(0.35, 0.75), "k8s_event_count": rand_int(1, 6)}
    if fault_type == "memory_pressure":
        return {"affected_services_count": rand_int(1, 3), "latency_p95_delta": rand_float(30, 150), "error_rate_delta": rand_float(10, 40), "restart_count": rand_int(0, 4), "cpu_usage_delta": rand_float(0, 20), "memory_usage_delta": rand_float(40, 95), "alert_count": rand_int(1, 4), "log_anomaly_score": rand_float(0.35, 0.75), "k8s_event_count": rand_int(1, 6)}
    if fault_type == "network_latency":
        return {"affected_services_count": rand_int(2, 5), "latency_p95_delta": rand_float(80, 350), "error_rate_delta": rand_float(10, 50), "restart_count": rand_int(0, 1), "cpu_usage_delta": rand_float(0, 10), "memory_usage_delta": rand_float(0, 10), "alert_count": rand_int(2, 5), "log_anomaly_score": rand_float(0.35, 0.7), "k8s_event_count": rand_int(0, 3)}
    if fault_type == "packet_loss":
        return {"affected_services_count": rand_int(2, 4), "latency_p95_delta": rand_float(70, 250), "error_rate_delta": rand_float(15, 55), "restart_count": rand_int(0, 1), "cpu_usage_delta": rand_float(0, 10), "memory_usage_delta": rand_float(0, 10), "alert_count": rand_int(2, 5), "log_anomaly_score": rand_float(0.4, 0.8), "k8s_event_count": rand_int(0, 3)}
    if fault_type == "restart_loop":
        return {"affected_services_count": rand_int(1, 4), "latency_p95_delta": rand_float(30, 200), "error_rate_delta": rand_float(20, 80), "restart_count": rand_int(4, 12), "cpu_usage_delta": rand_float(0, 20), "memory_usage_delta": rand_float(0, 25), "alert_count": rand_int(2, 6), "log_anomaly_score": rand_float(0.55, 0.95), "k8s_event_count": rand_int(5, 15)}
    if fault_type == "traffic_surge":
        return {"affected_services_count": rand_int(2, 5), "latency_p95_delta": rand_float(80, 260), "error_rate_delta": rand_float(5, 45), "restart_count": rand_int(0, 2), "cpu_usage_delta": rand_float(35, 95), "memory_usage_delta": rand_float(10, 45), "alert_count": rand_int(2, 5), "log_anomaly_score": rand_float(0.2, 0.6), "k8s_event_count": rand_int(0, 3)}
    raise ValueError(f"Unsupported fault_type: {fault_type}")


def calculate_severity(critical_service_flag: int, affected_services_count: int, latency_p95_delta: float, error_rate_delta: float, restart_count: int, cpu_usage_delta: float, memory_usage_delta: float, alert_count: int, log_anomaly_score: float, k8s_event_count: int) -> str:
    score = 0
    if critical_service_flag == 1:
        score += 2
    if affected_services_count >= 4:
        score += 2
    elif affected_services_count >= 2:
        score += 1
    if latency_p95_delta >= 250:
        score += 2
    elif latency_p95_delta >= 120:
        score += 1
    if error_rate_delta >= 60:
        score += 3
    elif error_rate_delta >= 30:
        score += 2
    elif error_rate_delta >= 10:
        score += 1
    if restart_count >= 5:
        score += 2
    elif restart_count >= 2:
        score += 1
    if cpu_usage_delta >= 80:
        score += 1
    if memory_usage_delta >= 80:
        score += 1
    if alert_count >= 5:
        score += 2
    elif alert_count >= 3:
        score += 1
    if log_anomaly_score >= 0.8:
        score += 2
    elif log_anomaly_score >= 0.5:
        score += 1
    if k8s_event_count >= 8:
        score += 1
    if score <= 2:
        return "low"
    if score <= 5:
        return "medium"
    if score <= 8:
        return "high"
    return "critical"


def generate_dataset(n_samples: int) -> pd.DataFrame:
    rows = []
    for _ in range(n_samples):
        fault_type = random.choice(FAULT_TYPES)
        target_service = random.choice(SERVICES)
        critical_service_flag = 1 if target_service in CRITICAL_SERVICES else 0
        numeric = generate_features_for_fault(fault_type)
        severity_label = calculate_severity(critical_service_flag=critical_service_flag, **numeric)
        rows.append({
            "incident_id": str(uuid.uuid4()),
            "fault_type": fault_type,
            "target_service": target_service,
            "critical_service_flag": critical_service_flag,
            **numeric,
            "severity_label": severity_label,
        })
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=5000)
    parser.add_argument("--output", type=Path, default=project_root() / "aiops" / "data" / "incident_severity_dataset.csv")
    args = parser.parse_args()

    df = generate_dataset(args.rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f"Saved dataset to {args.output} with {len(df)} rows")


if __name__ == "__main__":
    main()
