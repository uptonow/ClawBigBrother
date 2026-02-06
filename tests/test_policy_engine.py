"""Tests for policy engine (no Redis/DB)."""

from pathlib import Path

import pytest

from clawbigbrother.models.events import Action, Actor, EventContext, UnifiedEvent
from clawbigbrother.models.decisions import Outcome
from clawbigbrother.services.policy_engine import PolicyEngine


@pytest.fixture
def policy_engine(tmp_path: Path) -> PolicyEngine:
    """Policy engine with temp policy file."""
    policy_file = tmp_path / "policies.yaml"
    policy_file.write_text("""
domain_blocklist: ["malware.example"]
action_type_blocklist: ["COMMAND_EXEC"]
keyword_blocklist: ["password"]
deny_command_exec_by_default: true
risk_hold_threshold: 50
""")
    import os
    os.environ["CLAWBB_POLICIES_PATH"] = str(policy_file)
    engine = PolicyEngine()
    engine.reload_policy()
    return engine


def test_deny_command_exec(policy_engine: PolicyEngine) -> None:
    """COMMAND_EXEC should be denied."""
    event = UnifiedEvent(
        event_id="evt-1",
        source="test",
        action=Action(type="COMMAND_EXEC", target="/bin/bash"),
        actor=Actor(agent_id="a1"),
    )
    decision = policy_engine.evaluate(event)
    assert decision.outcome == Outcome.DENY
    assert decision.risk_score >= 100


def test_deny_domain_blocklist(policy_engine: PolicyEngine) -> None:
    """Blocked domain should be denied."""
    event = UnifiedEvent(
        event_id="evt-2",
        source="proxy",
        action=Action(type="PROXY", target="https://malware.example/bad", params={"domain": "malware.example"}),
        actor=Actor(agent_id="a1"),
    )
    decision = policy_engine.evaluate(event)
    assert decision.outcome == Outcome.DENY


def test_hold_keyword(policy_engine: PolicyEngine) -> None:
    """Content with 'password' should be HOLD."""
    event = UnifiedEvent(
        event_id="evt-3",
        source="social_gateway",
        action=Action(type="SOCIAL_POST", target="twitter"),
        context=EventContext(content_preview="My password is 123"),
        actor=Actor(agent_id="a1"),
    )
    decision = policy_engine.evaluate(event)
    assert decision.outcome == Outcome.HOLD


def test_allow_safe_request(policy_engine: PolicyEngine) -> None:
    """Safe web request should be ALLOW."""
    event = UnifiedEvent(
        event_id="evt-4",
        source="proxy",
        action=Action(type="PROXY", target="https://api.safe.com/ok", params={"domain": "api.safe.com"}),
        actor=Actor(agent_id="a1"),
    )
    decision = policy_engine.evaluate(event)
    assert decision.outcome == Outcome.ALLOW
