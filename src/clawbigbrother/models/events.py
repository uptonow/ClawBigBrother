"""Unified event schema (Pydantic) and related types."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class Actor(BaseModel):
    """Actor performing the action (agent, run, user)."""

    agent_id: Optional[str] = None
    run_id: Optional[str] = None
    user: Optional[str] = None


class Action(BaseModel):
    """Action type, verb, target, and params."""

    type: str = Field(..., description="e.g. WEB_REQUEST, PROXY, FILE_WRITE, COMMAND_EXEC, SOCIAL_POST")
    verb: Optional[str] = None
    target: Optional[str] = None
    params: Optional[dict[str, Any]] = None


class EventContext(BaseModel):
    """Context: trace, parent, risk hints, content hash/preview."""

    trace_id: Optional[str] = None
    parent_event_id: Optional[str] = None
    risk_hints: Optional[list[str]] = None
    content_hash: Optional[str] = None
    content_preview: Optional[str] = Field(None, max_length=500)


class UnifiedEvent(BaseModel):
    """Unified event schema for all ingested events."""

    event_id: str = Field(..., description="Unique event identifier")
    ts: datetime = Field(default_factory=datetime.utcnow)
    source: str = Field(..., description="e.g. openclaw_webhook, proxy, filesystem, social_gateway")
    actor: Actor = Field(default_factory=Actor)
    action: Action = Field(...)
    context: EventContext = Field(default_factory=EventContext)

    model_config = {"ser_json_timedelta": "iso8601"}


# Alias for API/docs
Event = UnifiedEvent
