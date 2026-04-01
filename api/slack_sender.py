from __future__ import annotations

import os
from typing import Dict, Any

import requests


SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()
SLACK_SEND_TIMEOUT_SEC = float(os.getenv("SLACK_SEND_TIMEOUT_SEC", "5"))


def slack_enabled() -> bool:
    return bool(SLACK_WEBHOOK_URL)


def send_to_slack(text: str) -> Dict[str, Any]:
    if not slack_enabled():
        return {
            "sent": False,
            "reason": "SLACK_WEBHOOK_URL is not configured",
        }

    payload = {"text": text}

    try:
        response = requests.post(
            SLACK_WEBHOOK_URL,
            json=payload,
            timeout=SLACK_SEND_TIMEOUT_SEC,
        )

        return {
            "sent": response.status_code == 200 and response.text.strip().lower() == "ok",
            "status_code": response.status_code,
            "response_text": response.text[:1000],
        }
    except Exception as e:
        return {
            "sent": False,
            "reason": str(e),
        }
