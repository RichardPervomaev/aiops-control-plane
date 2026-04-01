from typing import Literal

IncidentStatus = Literal["open", "mitigated", "resolved", "closed"]

_ALLOWED = {
    "open": {"mitigated", "resolved", "closed"},
    "mitigated": {"resolved", "closed"},
    "resolved": {"closed"},
    "closed": set(),
}

def initial_status() -> IncidentStatus:
    return "open"

def next_status(current: IncidentStatus, target: IncidentStatus) -> IncidentStatus:
    if current == target:
        return current
    if target not in _ALLOWED[current]:
        raise ValueError(f"Invalid transition: {current} -> {target}")
    return target
