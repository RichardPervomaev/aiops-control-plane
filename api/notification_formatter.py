from __future__ import annotations

from typing import Any, Dict, List


def yes_no(value: bool) -> str:
    return "yes" if value else "no"


def format_probability_lines(probabilities: Dict[str, float]) -> List[str]:
    order = ["critical", "high", "medium", "low"]
    lines = []
    for key in order:
        if key in probabilities:
            lines.append(f"- {key}: {probabilities[key]:.4f}")
    return lines


def build_notification_markdown(
    source: str,
    alert_name: str,
    service: str,
    status: str,
    normalized_incident: Dict[str, Any],
    ml_decision: Dict[str, Any],
    investigation_summary: Dict[str, Any],
) -> str:
    severity = ml_decision.get("severity_label", "unknown")
    confidence = ml_decision.get("confidence", 0.0)
    page_oncall = ml_decision.get("page_oncall", False)
    root_cause_hint = ml_decision.get("root_cause_hint", "")
    recommended_action = ml_decision.get("recommended_action", "")
    probabilities = ml_decision.get("probabilities", {})

    why_lines = investigation_summary.get("why", [])
    next_steps = investigation_summary.get("next_steps", [])

    parts: List[str] = []

    parts.append(f"## [AIOps] {alert_name}")
    parts.append("")
    parts.append(f"**Service:** `{service}`")
    parts.append(f"**Source:** `{source}`")
    parts.append(f"**Status:** `{status}`")
    parts.append(f"**Fault type:** `{normalized_incident.get('fault_type', 'unknown')}`")
    parts.append("")
    parts.append("### ML decision")
    parts.append(f"- **Severity:** `{severity}`")
    parts.append(f"- **Confidence:** `{confidence:.4f}`")
    parts.append(f"- **Page on-call:** `{yes_no(page_oncall)}`")
    parts.append("")
    parts.append("### Why")
    if why_lines:
        parts.extend([f"- {line}" for line in why_lines])
    else:
        parts.append("- No investigation details available.")
    parts.append("")
    parts.append("### What to do")
    if next_steps:
        parts.extend([f"- {line}" for line in next_steps])
    else:
        parts.append("- No next steps available.")
    parts.append("")
    parts.append("### Root cause hint")
    parts.append(f"- {root_cause_hint}")
    parts.append("")
    parts.append("### Recommended action")
    parts.append(f"- {recommended_action}")
    parts.append("")
    parts.append("### Class probabilities")
    prob_lines = format_probability_lines(probabilities)
    if prob_lines:
        parts.extend(prob_lines)
    else:
        parts.append("- No probability data available.")

    return "\n".join(parts)


def build_notification_plain(
    source: str,
    alert_name: str,
    service: str,
    status: str,
    normalized_incident: Dict[str, Any],
    ml_decision: Dict[str, Any],
    investigation_summary: Dict[str, Any],
) -> str:
    severity = ml_decision.get("severity_label", "unknown")
    confidence = ml_decision.get("confidence", 0.0)
    page_oncall = ml_decision.get("page_oncall", False)
    root_cause_hint = ml_decision.get("root_cause_hint", "")
    recommended_action = ml_decision.get("recommended_action", "")
    probabilities = ml_decision.get("probabilities", {})

    why_lines = investigation_summary.get("why", [])
    next_steps = investigation_summary.get("next_steps", [])

    lines: List[str] = []

    lines.append(f"[AIOps] {alert_name}")
    lines.append(f"Service: {service}")
    lines.append(f"Source: {source}")
    lines.append(f"Status: {status}")
    lines.append(f"Fault type: {normalized_incident.get('fault_type', 'unknown')}")
    lines.append("")
    lines.append("ML decision:")
    lines.append(f"- Severity: {severity}")
    lines.append(f"- Confidence: {confidence:.4f}")
    lines.append(f"- Page on-call: {yes_no(page_oncall)}")
    lines.append("")
    lines.append("Why:")
    if why_lines:
        lines.extend([f"- {line}" for line in why_lines])
    else:
        lines.append("- No investigation details available.")
    lines.append("")
    lines.append("What to do:")
    if next_steps:
        lines.extend([f"- {line}" for line in next_steps])
    else:
        lines.append("- No next steps available.")
    lines.append("")
    lines.append("Root cause hint:")
    lines.append(f"- {root_cause_hint}")
    lines.append("")
    lines.append("Recommended action:")
    lines.append(f"- {recommended_action}")
    lines.append("")
    lines.append("Class probabilities:")
    prob_lines = format_probability_lines(probabilities)
    if prob_lines:
        lines.extend(prob_lines)
    else:
        lines.append("- No probability data available.")

    return "\n".join(lines)
