"""Gate: decision endpoint for egress proxy (lightweight Level-1 check)."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from clawbigbrother.api.deps import get_policy_engine
from clawbigbrother.models.events import Action, Actor, EventContext, UnifiedEvent
from clawbigbrother.services.policy_engine import PolicyEngine

router = APIRouter(prefix="/gate", tags=["gate"])


class GateDecisionResponse(BaseModel):
    """Response for proxy decision."""

    outcome: str
    reason: str
    request_id: str


@router.get("/decision", response_model=GateDecisionResponse)
async def gate_decision(
    actor_id: str = Query(..., description="Actor/agent identifier"),
    url: str = Query("", description="Request URL"),
    method: str = Query("GET", description="HTTP method"),
    policy: PolicyEngine = Depends(get_policy_engine),
) -> GateDecisionResponse:
    """
    Lightweight Level-1 policy check for egress proxy.
    Use cached decision if present; else build synthetic event and evaluate.
    """
    import uuid
    request_id = f"req-{uuid.uuid4().hex[:12]}"
    # Check cache: by (actor_id, url, method) we could store recent decisions in Redis
    # For MVP we do fresh policy check each time
    domain = ""
    if url:
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc or ""
        except Exception:
            pass
    event = UnifiedEvent(
        event_id=request_id,
        source="gate_proxy",
        actor=Actor(agent_id=actor_id),
        action=Action(
            type="PROXY",
            verb=method,
            target=url,
            params={"domain": domain},
        ),
        context=EventContext(),
    )
    decision = policy.evaluate(event)
    return GateDecisionResponse(
        outcome=decision.outcome.value,
        reason=decision.rationale or "policy evaluation",
        request_id=request_id,
    )
