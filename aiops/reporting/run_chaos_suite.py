import json
import subprocess
import time
from pathlib import Path

NAMESPACE = "ml-platform"
COLLECTOR_LABEL = "app=pseudo-prod-collector"
SERVICE_URL = "http://pseudo-prod-service:8010/chaos/apply"
EVENT_FILE = "/tmp/pseudo_prod_collector_events.jsonl"

SCENARIOS = [
    "reset",
    "jvm_heap_spike",
    "reset",
    "dependency_timeout",
    "reset",
    "packet_loss",
    "reset",
    "restart_loop",
    "reset",
    "cpu_spike",
    "reset",
    "network_latency",
    "reset",
    "traffic_surge",
]

WAIT_AFTER_SCENARIO_SEC = 7


def run(cmd: list[str]) -> str:
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def get_collector_pod() -> str:
    out = run([
        "kubectl", "get", "pods",
        "-n", NAMESPACE,
        "-l", COLLECTOR_LABEL,
        "-o", "json",
    ])
    data = json.loads(out)
    items = data.get("items", [])
    if not items:
        raise RuntimeError("Collector pod not found")
    return items[0]["metadata"]["name"]


def post_scenario(pod_name: str, scenario: str) -> str:
    py = (
        "import requests; "
        f"print(requests.post('{SERVICE_URL}', json={{'scenario':'{scenario}'}}, timeout=20).text)"
    )
    return run([
        "kubectl", "exec", "-n", NAMESPACE, pod_name, "--",
        "python", "-c", py
    ])


def read_events(pod_name: str) -> list[dict]:
    shell = (
        f"test -f {EVENT_FILE} && cat {EVENT_FILE} || true"
    )
    out = run([
        "kubectl", "exec", "-n", NAMESPACE, pod_name, "--",
        "sh", "-c", shell
    ])
    events = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            pass
    return events


def summarize_event(event: dict) -> str:
    incident = event.get("incident", {})
    result = event.get("model_result", {})
    return (
        f"fault_type={incident.get('fault_type')} | "
        f"service={incident.get('target_service')} | "
        f"severity={result.get('severity_label')} | "
        f"confidence={result.get('confidence')} | "
        f"page_oncall={result.get('page_oncall')}"
    )


def main() -> None:
    pod_name = get_collector_pod()
    print(f"Collector pod: {pod_name}")

    before = read_events(pod_name)
    before_count = len(before)
    print(f"Existing events: {before_count}")
    print("-" * 80)

    last_seen_count = before_count

    for scenario in SCENARIOS:
        print(f"Applying scenario: {scenario}")
        response = post_scenario(pod_name, scenario)
        print(f"Chaos response: {response}")

        time.sleep(WAIT_AFTER_SCENARIO_SEC)

        events = read_events(pod_name)
        current_count = len(events)

        if scenario == "reset":
            print("Reset applied, no scoring expected.")
        else:
            if current_count > last_seen_count:
                new_events = events[last_seen_count:current_count]
                for ev in new_events:
                    print("New event:", summarize_event(ev))
                    model_result = ev.get("model_result", {})
                    print("  recommended_action:", model_result.get("recommended_action"))
                    print("  root_cause_hint:", model_result.get("root_cause_hint"))
            else:
                print("No new event detected for this scenario.")

        last_seen_count = current_count
        print("-" * 80)

    print("Chaos suite finished.")


if __name__ == "__main__":
    main()
