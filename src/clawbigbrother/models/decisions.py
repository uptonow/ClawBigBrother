"""Decision and enforcement models."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class Outcome(str, Enum):
    """Policy outcome."""

    ALLOW = "ALLOW"
    DENY = "DENY"
    HOLD = "HOLD"
    RATE_LIMIT = "RATE_LIMIT"


class Enforcement(BaseModel):
    """Enforcement type and details."""

    type: str = Field(..., description="e.g. block, notify, queue_for_review")
    details: Optional[dict[str, Any]] = None


class UnifiedDecision(BaseModel):
    """Unified decision schema."""

    decision_id: str = Field(..., description="Unique decision identifier")
    event_id: str = Field(...)
    ts: datetime = Field(default_factory=datetime.utcnow)
    outcome: Outcome = Field(...)
    policy_hits: list[str] = Field(default_factory=list)
    risk_score: int = Field(default=0, ge=0, le=100)
    rationale: Optional[str] = None
    enforcement: Optional[Enforcement] = None

    model_config = {"ser_json_timedelta": "iso8601"}


# Alias
Decision = UnifiedDecision
