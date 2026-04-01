from pydantic import BaseModel
from fastapi import HTTPException


class RemediationRequest(BaseModel):
    service: str
    action: str
    incident: dict


PSEUDO_PROD_RUNTIME_STATE = {
    "degraded_mode": False,
    "worker_scale": 1,
    "memory_protection": False,
    "concurrency_limit": 100,
    "last_action": None,
}


@app.post("/remediation/execute")
def execute_remediation(request: RemediationRequest):
    action = request.action

    if action == "enable_degraded_mode":
        PSEUDO_PROD_RUNTIME_STATE["degraded_mode"] = True
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        return {"status": "ok", "action": action, "effect": "degraded mode enabled"}

    if action == "scale_out_workers":
        PSEUDO_PROD_RUNTIME_STATE["worker_scale"] += 1
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        return {"status": "ok", "action": action, "effect": "worker scale increased"}

    if action == "enable_memory_protection":
        PSEUDO_PROD_RUNTIME_STATE["memory_protection"] = True
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        return {"status": "ok", "action": action, "effect": "memory protection enabled"}

    if action == "restart_service_simulation":
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        return {"status": "ok", "action": action, "effect": "service restart simulated"}

    if action == "reduce_concurrency":
        PSEUDO_PROD_RUNTIME_STATE["concurrency_limit"] = max(
            10, PSEUDO_PROD_RUNTIME_STATE["concurrency_limit"] - 20
        )
        PSEUDO_PROD_RUNTIME_STATE["last_action"] = action
        return {"status": "ok", "action": action, "effect": "concurrency reduced"}

    raise HTTPException(status_code=400, detail=f"unsupported remediation action: {action}")
