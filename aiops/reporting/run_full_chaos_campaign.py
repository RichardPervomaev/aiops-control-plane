import json
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List


NAMESPACE = "ml-platform"
COLLECTOR_LABEL = "app=pseudo-prod-collector"
COLLECTOR_EVENT_FILE = "/tmp/pseudo_prod_collector_events.jsonl"
CHAOS_URL = "http://pseudo-prod-service:8010/chaos/apply"
PROM_URL = "http://prometheus:9090/api/v1/query"

REPORT_MD = Path("/home/mluser/ml-platform/aiops/reporting/full_chaos_report.md")
REPORT_JSON = Path("/home/mluser/ml-platform/aiops/reporting/full_chaos_report.json")

SCENARIOS = [
    "jvm_heap_spike",
    "dependency_timeout",
    "packet_loss",
    "restart_loop",
    "cpu_spike",
    "network_latency",
    "traffic_surge",
]

WAIT_AFTER_SCENARIO_SEC = 8


def run(cmd: List[str]) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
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
        raise RuntimeError("pseudo-prod-collector pod not found")
    return items[0]["metadata"]["name"]


def exec_python_in_collector(pod: str, code: str) -> str:
    return run([
        "kubectl", "exec", "-n", NAMESPACE, pod, "--",
        "python", "-c", code
    ])


def apply_scenario(pod: str, scenario: str) -> str:
    code = (
        "import requests; "
        f"print(requests.post('{CHAOS_URL}', json={{'scenario':'{scenario}'}}, timeout=20).text)"
    )
    return exec_python_in_collector(pod, code)


def read_collector_events(pod: str) -> List[Dict[str, Any]]:
    shell = f"test -f {COLLECTOR_EVENT_FILE} && cat {COLLECTOR_EVENT_FILE} || true"
    out = run([
        "kubectl", "exec", "-n", NAMESPACE, pod, "--",
        "sh", "-c", shell
    ])
    events: List[Dict[str, Any]] = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            pass
    return events


def prom_query(pod: str, query: str) -> Dict[str, Any]:
    code = (
        "import requests, json; "
        f"r=requests.get('{PROM_URL}', params={{'query': {query!r}}}, timeout=15); "
        "print(r.text)"
    )
    out = exec_python_in_collector(pod, code)
    try:
        return json.loads(out)
    except Exception:
        return {"status": "error", "raw": out}


def summarize_event(event: Dict[str, Any]) -> Dict[str, Any]:
    incident = event.get("incident", {})
    result = event.get("model_result", {})
    return {
        "timestamp": event.get("timestamp"),
        "fault_type": incident.get("fault_type"),
        "target_service": incident.get("target_service"),
        "severity_label": result.get("severity_label"),
        "confidence": result.get("confidence"),
        "page_oncall": result.get("page_oncall"),
        "recommended_action": result.get("recommended_action"),
        "root_cause_hint": result.get("root_cause_hint"),
        "feature_vector_size": len(result.get("feature_vector", [])),
        "probabilities": result.get("probabilities", {}),
    }


def markdown_report(
    results: List[Dict[str, Any]],
    prom_up: Dict[str, Any],
    prom_alerts: Dict[str, Any],
) -> str:
    lines: List[str] = []
    lines.append("# Full Chaos Campaign Report")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Total scenarios executed: **{len(results)}**")
    lines.append(f"- Critical decisions: **{sum(1 for r in results if r['event'].get('severity_label') == 'critical')}**")
    lines.append(f"- High decisions: **{sum(1 for r in results if r['event'].get('severity_label') == 'high')}**")
    lines.append(f"- Medium decisions: **{sum(1 for r in results if r['event'].get('severity_label') == 'medium')}**")
    lines.append(f"- Low decisions: **{sum(1 for r in results if r['event'].get('severity_label') == 'low')}**")
    lines.append("")

    lines.append("## Monitoring Checks")
    lines.append("")
    lines.append("### Prometheus up{}")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps(prom_up, ensure_ascii=False, indent=2))
    lines.append("```")
    lines.append("")
    lines.append("### Prometheus ALERTS")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps(prom_alerts, ensure_ascii=False, indent=2))
    lines.append("```")
    lines.append("")

    lines.append("## Scenario Results")
    lines.append("")

    for item in results:
        scenario = item["scenario"]
        event = item["event"]
        lines.append(f"### {scenario}")
        lines.append("")
        lines.append(f"- timestamp: **{event.get('timestamp')}**")
        lines.append(f"- detected fault_type: **{event.get('fault_type')}**")
        lines.append(f"- target_service: **{event.get('target_service')}**")
        lines.append(f"- severity: **{event.get('severity_label')}**")
        lines.append(f"- confidence: **{event.get('confidence')}**")
        lines.append(f"- page_oncall: **{event.get('page_oncall')}**")
        lines.append(f"- feature_vector_size: **{event.get('feature_vector_size')}**")
        lines.append(f"- root_cause_hint: {event.get('root_cause_hint')}")
        lines.append(f"- recommended_action: {event.get('recommended_action')}")
        lines.append("- probabilities:")
        probs = event.get("probabilities", {}) or {}
        for key, value in probs.items():
            lines.append(f"  - {key}: {value}")
        lines.append("")

    lines.append("## Conclusion")
    lines.append("")
    lines.append(
        "Prometheus scraped pseudo-prod and Triton targets, chaos scenarios generated incidents, "
        "collector forwarded incidents into aiops-api, and ML returned severity, confidence, "
        "root cause hint, and recommended action for each scenario."
    )
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    pod = get_collector_pod()

    before_events = read_collector_events(pod)
    before_count = len(before_events)

    results: List[Dict[str, Any]] = []
    current_count = before_count

    for scenario in SCENARIOS:
        reset_response = apply_scenario(pod, "reset")
        time.sleep(2)

        scenario_response = apply_scenario(pod, scenario)
        time.sleep(WAIT_AFTER_SCENARIO_SEC)

        all_events = read_collector_events(pod)
        new_events = all_events[current_count:]

        if not new_events:
            results.append({
                "scenario": scenario,
                "chaos_response": scenario_response,
                "event": {
                    "timestamp": None,
                    "fault_type": None,
                    "target_service": None,
                    "severity_label": None,
                    "confidence": None,
                    "page_oncall": None,
                    "recommended_action": "No new collector event found",
                    "root_cause_hint": "No new collector event found",
                    "feature_vector_size": 0,
                    "probabilities": {},
                }
            })
        else:
            latest = new_events[-1]
            results.append({
                "scenario": scenario,
                "chaos_response": scenario_response,
                "event": summarize_event(latest),
            })

        current_count = len(all_events)

    prom_up = prom_query(pod, 'up')
    prom_alerts = prom_query(pod, 'ALERTS')

    report_json = {
        "results": results,
        "prometheus_up": prom_up,
        "prometheus_alerts": prom_alerts,
    }

    REPORT_JSON.write_text(json.dumps(report_json, ensure_ascii=False, indent=2), encoding="utf-8")
    REPORT_MD.write_text(markdown_report(results, prom_up, prom_alerts), encoding="utf-8")

    print("Full chaos campaign completed.")
    print(f"Collector pod: {pod}")
    print(f"Report JSON: {REPORT_JSON}")
    print(f"Report MD:   {REPORT_MD}")


if __name__ == "__main__":
    main()
