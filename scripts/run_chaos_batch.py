import json
import time
import requests

PSEUDO = "http://pseudo-prod-service:8010"
API = "http://127.0.0.1:8000"

SCENARIOS = [
    "jvm_heap_spike",
    "dependency_timeout",
    "packet_loss",
    "restart_loop",
    "cpu_spike",
    "network_latency",
    "traffic_surge",
]

def parse_metrics(text: str):
    result = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or " " not in line:
            continue
        metric_part, value_part = line.rsplit(" ", 1)
        metric_name = metric_part.split("{", 1)[0]
        try:
            result[metric_name] = float(value_part)
        except ValueError:
            pass
    return result

def get_metrics():
    r = requests.get(f"{PSEUDO}/metrics", timeout=10)
    r.raise_for_status()
    return parse_metrics(r.text)

def apply_scenario(name: str):
    r = requests.post(f"{PSEUDO}/chaos/apply", json={"scenario": name}, timeout=10)
    r.raise_for_status()
    return r.json()

def build_payload(alert_name: str, metrics: dict):
    return {
        "source": "grafana",
        "alert_name": alert_name,
        "service": "checkout",
        "status": "firing",
        "labels": {
            "team": "platform",
            "critical_service_flag": int(metrics.get("aiops_critical_service_flag", 0)),
            "affected_services_count": int(metrics.get("aiops_affected_services_count", 1)),
        },
        "annotations": {
            "summary": f"Scenario {alert_name}"
        },
        "values": {
            "cpu_usage_percent": metrics.get("aiops_cpu_usage_percent", 0.0),
            "memory_usage_percent": metrics.get("aiops_memory_usage_percent", 0.0),
            "latency_p95_ms": metrics.get("aiops_latency_p95_ms", 0.0),
            "error_rate_percent": metrics.get("aiops_error_rate_percent", 0.0),
            "restart_count": int(metrics.get("aiops_restart_count", 0.0)),
            "alert_count": int(metrics.get("aiops_alert_count", 0.0)),
            "log_anomaly_score": metrics.get("aiops_log_anomaly_score", 0.0),
            "k8s_event_count": int(metrics.get("aiops_k8s_event_count", 0.0)),
        },
        "raw_payload": {
            "origin": "chaos-batch-run"
        }
    }

def short_snapshot(metrics: dict):
    return {
        "latency_p95_ms": metrics.get("aiops_latency_p95_ms"),
        "error_rate_percent": metrics.get("aiops_error_rate_percent"),
        "cpu_usage_percent": metrics.get("aiops_cpu_usage_percent"),
        "memory_usage_percent": metrics.get("aiops_memory_usage_percent"),
        "restart_count": metrics.get("aiops_restart_count"),
        "alert_count": metrics.get("aiops_alert_count"),
        "log_anomaly_score": metrics.get("aiops_log_anomaly_score"),
        "k8s_event_count": metrics.get("aiops_k8s_event_count"),
    }

def call_notify(payload: dict):
    r = requests.post(f"{API}/aiops/alerts/webhook/notify", json=payload, timeout=30)
    r.raise_for_status()
    return r.json()

def call_autoremediate(payload: dict):
    r = requests.post(f"{API}/aiops/alerts/webhook/autoremediate", json=payload, timeout=30)
    r.raise_for_status()
    return r.json()

def save_summary_to_portal(summary: list):
    r = requests.post(f"{API}/aiops/portal/chaos-summary", json=summary, timeout=30)
    r.raise_for_status()
    return r.json()

def main():
    all_results = []

    print("=" * 120)
    print("START CHAOS BATCH RUN")
    print("=" * 120)

    for scenario in SCENARIOS:
        print("\n" + "=" * 120)
        print("SCENARIO:", scenario)

        apply_scenario("reset")
        time.sleep(1)

        before_apply = get_metrics()

        apply_scenario(scenario)
        time.sleep(1)

        scenario_metrics = get_metrics()
        payload = build_payload(f"Chaos_{scenario}", scenario_metrics)

        notify_data = call_notify(payload)
        auto_data = call_autoremediate(payload)

        time.sleep(1)
        after_auto = get_metrics()

        summary = {
            "scenario": scenario,
            "before": short_snapshot(before_apply),
            "chaos_metrics": short_snapshot(scenario_metrics),
            "normalized_fault_type": notify_data["normalized_incident"]["fault_type"],
            "severity": notify_data["ml_decision"]["severity_label"],
            "confidence": notify_data["ml_decision"]["confidence"],
            "model_name": notify_data["ml_decision"]["model_name"],
            "inference_mode": notify_data["ml_decision"].get("inference_mode"),
            "recommended_action": notify_data["ml_decision"]["recommended_action"],
            "root_cause_hint": notify_data["ml_decision"]["root_cause_hint"],
            "page_oncall": notify_data["ml_decision"]["page_oncall"],
            "why": notify_data["investigation_summary"]["why"],
            "next_steps": notify_data["investigation_summary"]["next_steps"],
            "autonomous_action": auto_data.get("autonomous_action"),
            "execution_status": auto_data.get("execution_status"),
            "validation_status": auto_data.get("validation_status"),
            "validation_reason": auto_data.get("validation_reason"),
            "before_metrics_validation": auto_data.get("before_metrics"),
            "after_metrics_validation": auto_data.get("after_metrics"),
            "after_auto": short_snapshot(after_auto),
        }

        all_results.append(summary)
        print(json.dumps(summary, ensure_ascii=False, indent=2))

        time.sleep(2)

    print("\n" + "=" * 120)
    print("FULL SUMMARY")
    print("=" * 120)
    print(json.dumps(all_results, ensure_ascii=False, indent=2))

    save_resp = save_summary_to_portal(all_results)
    print("\nSaved chaos summary into persistent portal state:")
    print(json.dumps(save_resp, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
