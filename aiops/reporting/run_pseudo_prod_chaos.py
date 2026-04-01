from __future__ import annotations

import time
from typing import Any

import requests


CHAOS_URL = "http://localhost:8010/chaos/apply"
RESET_URL = "http://localhost:8010/chaos/reset"
WORK_URL = "http://localhost:8010/work"
STATE_URL = "http://localhost:8010/state"

SCENARIOS: list[dict[str, Any]] = [
    {"fault_type": "jvm_heap", "intensity": 0.95, "duration": 20},
    {"fault_type": "cpu_spike", "intensity": 0.80, "duration": 20},
    {"fault_type": "dependency_timeout", "intensity": 0.90, "duration": 20},
    {"fault_type": "network_latency", "intensity": 0.75, "duration": 20},
    {"fault_type": "restart_loop", "intensity": 0.85, "duration": 20},
]


def hit_workload(seconds: int) -> None:
    started = time.time()
    while time.time() - started < seconds:
        try:
            requests.get(WORK_URL, timeout=3)
        except Exception:
            pass
        time.sleep(0.5)


def main() -> None:
    print("Starting pseudo-prod chaos scenarios")

    for idx, scenario in enumerate(SCENARIOS, start=1):
        print(f"\n[{idx}/{len(SCENARIOS)}] applying {scenario}")
        requests.post(CHAOS_URL, json={
            "fault_type": scenario["fault_type"],
            "intensity": scenario["intensity"],
        }, timeout=5).raise_for_status()

        hit_workload(int(scenario["duration"]))

        state = requests.get(STATE_URL, timeout=5).json()
        print(
            f"state: fault={state['state']['fault_type']} "
            f"restart_count={state['state']['restart_count']} "
            f"error_count={state['state']['error_count']}"
        )

        requests.post(RESET_URL, timeout=5).raise_for_status()
        print("reset done")
        time.sleep(5)

    print("\nChaos run finished")
