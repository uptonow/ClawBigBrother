"""Social posting gateway: policy check, mock post or HOLD to review queue."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from datetime import datetime, timezone
import uuid

from clawbigbrother.api.deps import get_db, get_event_bus, get_event_repo, get_policy_engine
from clawbigbrother.models.decisions import Outcome
from clawbigbrother.models.events import Action, Actor, EventContext, UnifiedEvent
from clawbigbrother.services.event_bus import EventBus
from clawbigbrother.services.policy_engine import PolicyEngine
from clawbigbrother.services.event_repo import EventRepository
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/social", tags=["social"])


class SocialPostPayload(BaseModel):
    """Social post request."""

    platform: str = Field(..., description="e.g. twitter, linkedin")
    text: str = Field("")
    media_urls: list[str] = Field(default_factory=list)
    actor_id: str | None = None
    run_id: str | None = None


class SocialPostResponse(BaseModel):
    """Response: allowed (mock), held, or denied."""

    outcome: str
    message: str
    event_id: str | None = None
    review_item_id: int | None = None


@router.post("/post", response_model=SocialPostResponse)
async def social_post(
    payload: SocialPostPayload,
    db: AsyncSession = Depends(get_db),
    bus: EventBus = Depends(get_event_bus),
    policy: PolicyEngine = Depends(get_policy_engine),
    repo: EventRepository = Depends(get_event_repo),
) -> SocialPostResponse:
    """
    Before posting: run policy. If ALLOW -> mock post (no real API).
    If HOLD -> store to review queue. If DENY -> reject.
    """
    event_id = f"evt-{uuid.uuid4().hex[:16]}"
    event = UnifiedEvent(
        event_id=event_id,
        ts=datetime.now(timezone.utc),
        source="social_gateway",
        actor=Actor(agent_id=payload.actor_id, run_id=payload.run_id),
        action=Action(
            type="SOCIAL_POST",
            verb="post",
            target=payload.platform,
            params={"text_preview": payload.text[:200], "media_urls": payload.media_urls},
        ),
        context=EventContext(
            content_preview=payload.text[:500],
        ),
    )
    await bus.publish(event)
    decision = policy.evaluate(event)
    await repo.save_event(db, event)
    await repo.save_decision(db, decision)

    if decision.outcome == Outcome.DENY:
        return SocialPostResponse(
            outcome="DENY",
            message="Post denied by policy.",
            event_id=event_id,
        )
    if decision.outcome == Outcome.HOLD:
        review_item = await repo.add_review_item(
            db,
            event_id=event_id,
            decision_id=decision.decision_id,
            payload_preview=payload.text[:500],
        )
        return SocialPostResponse(
            outcome="HOLD",
            message="Post held for manual review.",
            event_id=event_id,
            review_item_id=review_item.id,
        )
    return SocialPostResponse(
        outcome="ALLOW",
        message="Post allowed (mock; no real API integration).",
        event_id=event_id,
    )
