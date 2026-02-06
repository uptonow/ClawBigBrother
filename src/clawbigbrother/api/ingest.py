"""Ingest endpoints: openclaw webhook, proxy log, and event normalization."""

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, Field

from clawbigbrother.models.events import Action, Actor, EventContext, UnifiedEvent
from clawbigbrother.api.deps import get_event_bus
from clawbigbrother.services.event_bus import EventBus

router = APIRouter(prefix="/ingest", tags=["ingest"])


def _make_event_id() -> str:
    return f"evt-{uuid.uuid4().hex[:16]}"


def _normalize_openclaw(payload: dict[str, Any]) -> UnifiedEvent:
    """Best-effort map arbitrary openclaw payload to UnifiedEvent."""
    event_id = payload.get("event_id") or payload.get("id") or _make_event_id()
    ts = payload.get("ts") or payload.get("timestamp") or datetime.now(timezone.utc)
    if isinstance(ts, str):
        try:
            ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            ts = datetime.now(timezone.utc)
    actor_data = payload.get("actor") or {}
    if isinstance(actor_data, str):
        actor_data = {}
    actor = Actor(
        agent_id=actor_data.get("agent_id"),
        run_id=actor_data.get("run_id"),
        user=actor_data.get("user"),
    )
    action_data = payload.get("action") or payload
    action_type = action_data.get("type") or action_data.get("action_type") or "UNKNOWN"
    action = Action(
        type=action_type,
        verb=action_data.get("verb"),
        target=action_data.get("target"),
        params=action_data.get("params"),
    )
    context_data = payload.get("context") or {}
    if isinstance(context_data, str):
        context_data = {}
    context = EventContext(
        trace_id=context_data.get("trace_id"),
        parent_event_id=context_data.get("parent_event_id"),
        risk_hints=context_data.get("risk_hints"),
        content_hash=context_data.get("content_hash"),
        content_preview=(context_data.get("content_preview") or "")[:500],
    )
    return UnifiedEvent(
        event_id=event_id,
        ts=ts,
        source="openclaw_webhook",
        actor=actor,
        action=action,
        context=context,
    )


@router.post("/openclaw")
async def ingest_openclaw(
    payload: dict[str, Any] = Body(default_factory=dict),
    bus: EventBus = Depends(get_event_bus),
) -> dict[str, str]:
    """Accept event from OpenClaw; map to unified schema; publish to stream."""
    try:
        event = _normalize_openclaw(payload)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid payload: {e}") from e
    await bus.publish(event)
    return {"event_id": event.event_id, "status": "accepted"}


class ProxyLogPayload(BaseModel):
    """Proxy log entry."""

    url: str | None = None
    method: str | None = None
    domain: str | None = None
    path: str | None = None
    status: int | None = None
    # JSON may send "bytes" (response size); avoid shadowing builtin
    bytes_transferred: int | None = None
    actor_id: str | None = None
    run_id: str | None = None

    model_config = {"extra": "ignore"}


@router.post("/proxy")
async def ingest_proxy(
    payload: ProxyLogPayload,
    bus: EventBus = Depends(get_event_bus),
) -> dict[str, str]:
    """Accept proxy log; map to unified event; publish."""
    event_id = _make_event_id()
    domain = payload.domain
    if not domain and payload.url:
        try:
            from urllib.parse import urlparse
            domain = urlparse(payload.url or "").netloc
        except Exception:
            domain = None
    event = UnifiedEvent(
        event_id=event_id,
        ts=datetime.now(timezone.utc),
        source="proxy",
        actor=Actor(agent_id=payload.actor_id, run_id=payload.run_id),
        action=Action(
            type="PROXY",
            verb=payload.method,
            target=payload.url,
            params={
                "domain": domain,
                "path": payload.path,
                "status": payload.status,
                "bytes": payload.bytes_transferred,
            },
        ),
        context=EventContext(),
    )
    await bus.publish(event)
    return {"event_id": event_id, "status": "accepted"}
