from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean


LIVE_EVENTS_PATH = Path("/home/mluser/ml-platform/aiops/data/live_incident_events.jsonl")
FEEDBACK_PATH = Path("/home/mluser/ml-platform/aiops/data/incident_feedback.jsonl")
REPORT_PATH = Path("/home/mluser/ml-platform/aiops/reporting/aiops_demo_report.md")


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []

    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def bullet_counter(counter: Counter) -> list[str]:
    if not counter:
        return ["- нет данных"]
    return [f"- **{k}**: {v}" for k, v in counter.most_common()]


def recent_items_block(items: list[dict], title_prefix: str, limit: int = 10) -> list[str]:
    if not items:
        return ["Нет данных."]

    lines: list[str] = []
    for idx, item in enumerate(items[-limit:], start=1):
        lines.append(f"### {title_prefix} #{idx}")
        lines.append("")
        for key, value in item.items():
            lines.append(f"- {key}: **{value}**")
        lines.append("")
    return lines


def build_report(events: list[dict], feedback: list[dict]) -> str:
    severity_counter = Counter(event.get("severity_label_predicted", "unknown") for event in events)
    service_counter = Counter(event.get("target_service", "unknown") for event in events)
    fault_counter = Counter(event.get("fault_type", "unknown") for event in events)
    oncall_counter = Counter(str(event.get("page_oncall", False)).lower() for event in events)

    useful_counter = Counter(str(item.get("was_useful", False)).lower() for item in feedback)
    label_pairs_counter = Counter(
        f"{item.get('predicted_severity_label', 'unknown')} -> {item.get('actual_severity_label', 'unknown')}"
        for item in feedback
    )

    confidences = [float(event.get("confidence", 0.0)) for event in events if "confidence" in event]
    avg_confidence = mean(confidences) if confidences else 0.0

    feedback_label_changes = sum(
        1 for item in feedback
        if item.get("predicted_severity_label") != item.get("actual_severity_label")
    )
    correction_rate = (
        feedback_label_changes / len(feedback) * 100.0
        if feedback else 0.0
    )

    lines: list[str] = [
        "# AIOps Demo Report",
        "",
        f"Generated at: **{datetime.now(timezone.utc).isoformat()} UTC**",
        "",
        "## Executive Summary",
        "",
        f"- Total scored incidents: **{len(events)}**",
        f"- Total feedback records: **{len(feedback)}**",
        f"- Average model confidence: **{avg_confidence:.4f}**",
        f"- Feedback label changes: **{feedback_label_changes}**",
        f"- Feedback correction rate: **{correction_rate:.1f}%**",
        "",
        "## Predicted Severity Distribution",
        "",
        *bullet_counter(severity_counter),
        "",
        "## Incidents by Target Service",
        "",
        *bullet_counter(service_counter),
        "",
        "## Incidents by Fault Type",
        "",
        *bullet_counter(fault_counter),
        "",
        "## On-call Decision Summary",
        "",
        *bullet_counter(oncall_counter),
        "",
        "## Feedback Usefulness",
        "",
        *bullet_counter(useful_counter),
        "",
        "## Predicted vs Actual Labels",
        "",
        *bullet_counter(label_pairs_counter),
        "",
        "## Recent Scored Incidents",
        "",
    ]

    recent_events = events[-10:]
    if recent_events:
        for idx, item in enumerate(recent_events, start=1):
            lines.extend([
                f"### Incident #{idx}",
                "",
                f"- timestamp: **{item.get('timestamp')}**",
                f"- fault_type: **{item.get('fault_type')}**",
                f"- target_service: **{item.get('target_service')}**",
                f"- predicted severity: **{item.get('severity_label_predicted')}**",
                f"- confidence: **{item.get('confidence')}**",
                f"- page_oncall: **{item.get('page_oncall')}**",
                f"- root_cause_hint: {item.get('root_cause_hint', '-')}",
                f"- recommended_action: {item.get('recommended_action', '-')}",
                "",
            ])
    else:
        lines.append("Нет данных.")
        lines.append("")

    lines.extend([
        "## Recent Feedback Records",
        "",
    ])

    recent_feedback = feedback[-10:]
    if recent_feedback:
        for idx, item in enumerate(recent_feedback, start=1):
            lines.extend([
                f"### Feedback #{idx}",
                "",
                f"- timestamp: **{item.get('timestamp')}**",
                f"- fault_type: **{item.get('fault_type')}**",
                f"- target_service: **{item.get('target_service')}**",
                f"- predicted: **{item.get('predicted_severity_label')}**",
                f"- actual: **{item.get('actual_severity_label')}**",
                f"- was_useful: **{item.get('was_useful')}**",
                f"- operator_note: {item.get('operator_note', '-')}",
                "",
            ])
    else:
        lines.append("Нет данных.")
        lines.append("")

    lines.extend([
        "## Conclusion",
        "",
        "Демо подтверждает end-to-end сценарий AIOps severity scoring: incident features -> Triton inference -> API enrichment -> live event logging -> human feedback -> последующий retraining.",
        "",
    ])

    return "\n".join(lines)


def main() -> None:
    events = load_jsonl(LIVE_EVENTS_PATH)
    feedback = load_jsonl(FEEDBACK_PATH)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report = build_report(events, feedback)
    REPORT_PATH.write_text(report, encoding="utf-8")

    print("Report generated successfully.")
    print(f"Live events: {len(events)}")
    print(f"Feedback records: {len(feedback)}")
    print(f"Report path: {REPORT_PATH}")


if __name__ == "__main__":
    main()
