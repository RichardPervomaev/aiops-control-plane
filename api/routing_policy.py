from __future__ import annotations

import os
from typing import Any, Dict


SLACK_NOTIFY_MIN_SEVERITY = os.getenv("SLACK_NOTIFY_MIN_SEVERITY", "high").strip().lower()
SLACK_NOTIFY_REQUIRE_PAGE = os.getenv("SLACK_NOTIFY_REQUIRE_PAGE", "false").strip().lower() == "true"

SEVERITY_RANK = {
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}


def should_notify_slack(ml_decision: Dict[str, Any]) -> Dict[str, Any]:
    severity = str(ml_decision.get("severity_label", "low")).lower()
    page_oncall = bool(ml_decision.get("page_oncall", False))

    current_rank = SEVERITY_RANK.get(severity, 0)
    required_rank = SEVERITY_RANK.get(SLACK_NOTIFY_MIN_SEVERITY, 3)

    if current_rank < required_rank:
        return {
            "notify": False,
            "reason": f"severity '{severity}' is below threshold '{SLACK_NOTIFY_MIN_SEVERITY}'",
        }

    if SLACK_NOTIFY_REQUIRE_PAGE and not page_oncall:
        return {
            "notify": False,
            "reason": "page_oncall is false while SLACK_NOTIFY_REQUIRE_PAGE=true",
        }

    return {
        "notify": True,
        "reason": f"severity '{severity}' passed routing policy",
    }
