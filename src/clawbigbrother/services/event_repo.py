"""Persist events and decisions to Postgres."""

import json
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from clawbigbrother.db.models import DecisionRow, EventRow, ReviewItemRow
from clawbigbrother.models.decisions import UnifiedDecision
from clawbigbrother.models.events import UnifiedEvent


class EventRepository:
    """Save and load events/decisions from DB."""

    @staticmethod
    def event_to_row(event: UnifiedEvent) -> EventRow:
        """Convert UnifiedEvent to EventRow."""
        return EventRow(
            event_id=event.event_id,
            ts=event.ts,
            source=event.source,
            actor_agent_id=event.actor.agent_id,
            actor_run_id=event.actor.run_id,
            actor_user=event.actor.user,
            action_type=event.action.type,
            action_verb=event.action.verb,
            action_target=event.action.target[:512] if event.action.target else None,
            action_params=json.dumps(event.action.params) if event.action.params else None,
            context_trace_id=event.context.trace_id,
            context_parent_event_id=event.context.parent_event_id,
            context_risk_hints=json.dumps(event.context.risk_hints) if event.context.risk_hints else None,
            context_content_hash=event.context.content_hash,
            context_content_preview=event.context.content_preview[:512] if event.context.content_preview else None,
        )

    @staticmethod
    def decision_to_row(decision: UnifiedDecision) -> DecisionRow:
        """Convert UnifiedDecision to DecisionRow."""
        return DecisionRow(
            decision_id=decision.decision_id,
            event_id=decision.event_id,
            ts=decision.ts,
            outcome=decision.outcome.value,
            policy_hits=json.dumps(decision.policy_hits) if decision.policy_hits else None,
            risk_score=decision.risk_score,
            rationale=decision.rationale,
            enforcement_type=decision.enforcement.type if decision.enforcement else None,
            enforcement_details=json.dumps(decision.enforcement.details) if decision.enforcement and decision.enforcement.details else None,
        )

    async def save_event(self, session: AsyncSession, event: UnifiedEvent) -> EventRow:
        """Persist event; return row."""
        row = self.event_to_row(event)
        session.add(row)
        await session.flush()
        return row

    async def save_decision(self, session: AsyncSession, decision: UnifiedDecision) -> DecisionRow:
        """Persist decision; return row."""
        row = self.decision_to_row(decision)
        session.add(row)
        await session.flush()
        return row

    async def get_decision_by_event_id(
        self, session: AsyncSession, event_id: str
    ) -> Optional[DecisionRow]:
        """Return latest decision for event_id if any."""
        q = select(DecisionRow).where(DecisionRow.event_id == event_id).order_by(DecisionRow.ts.desc()).limit(1)
        result = await session.execute(q)
        return result.scalar_one_or_none()

    async def add_review_item(
        self,
        session: AsyncSession,
        event_id: str,
        decision_id: str,
        payload_preview: Optional[str] = None,
    ) -> ReviewItemRow:
        """Create a review queue item (status=pending)."""
        row = ReviewItemRow(
            event_id=event_id,
            decision_id=decision_id,
            status="pending",
            payload_preview=payload_preview,
        )
        session.add(row)
        await session.flush()
        return row
