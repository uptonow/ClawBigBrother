"""Tests for Pydantic event and decision models."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from clawbigbrother.models.events import Action, Actor, EventContext, UnifiedEvent
from clawbigbrother.models.decisions import Outcome, UnifiedDecision, Enforcement


def test_unified_event_minimal() -> None:
    """UnifiedEvent requires event_id, source, action."""
    event = UnifiedEvent(
        event_id="evt-1",
        source="test",
        action=Action(type="WEB_REQUEST"),
    )
    assert event.event_id == "evt-1"
    assert event.source == "test"
    assert event.action.type == "WEB_REQUEST"
    assert event.actor.agent_id is None
    assert event.context.content_preview is None


def test_unified_event_full() -> None:
    """UnifiedEvent with all fields."""
    event = UnifiedEvent(
        event_id="evt-2",
        ts=datetime.now(timezone.utc),
        source="openclaw_webhook",
        actor=Actor(agent_id="a1", run_id="r1", user="u1"),
        action=Action(type="PROXY", verb="GET", target="https://x.com", params={"domain": "x.com"}),
        context=EventContext(trace_id="t1", content_preview="preview"),
    )
    assert event.actor.agent_id == "a1"
    assert event.action.params["domain"] == "x.com"
    assert event.context.content_preview == "preview"


def test_decision_outcomes() -> None:
    """UnifiedDecision outcome enum."""
    d = UnifiedDecision(
        decision_id="dec-1",
        event_id="evt-1",
        outcome=Outcome.DENY,
        policy_hits=["domain_blocklist"],
        risk_score=100,
        rationale="Blocked",
        enforcement=Enforcement(type="block", details={}),
    )
    assert d.outcome == Outcome.DENY
    assert d.risk_score == 100
