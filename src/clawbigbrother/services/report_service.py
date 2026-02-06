"""Daily report: aggregate decisions, store report, expose latest."""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from clawbigbrother.db.models import DailyReportRow, DecisionRow, EventRow


class ReportService:
    """Generate and store daily security report summary."""

    async def generate_daily_report(self, session: AsyncSession) -> DailyReportRow:
        """Aggregate last 24h decisions; create report row; return it."""
        now = datetime.now(timezone.utc)
        period_end = now
        period_start = now - timedelta(hours=24)

        # Counts by outcome
        outcome_counts = await session.execute(
            select(DecisionRow.outcome, func.count(DecisionRow.id))
            .where(DecisionRow.ts >= period_start, DecisionRow.ts < period_end)
            .group_by(DecisionRow.outcome)
        )
        by_outcome = {row[0]: row[1] for row in outcome_counts.fetchall()}

        # Top blocked domains (from events with action_type WEB_REQUEST/PROXY and decision DENY)
        # We don't have domain column on decisions; we need to join events and get action_target
        subq = (
            select(EventRow.action_target, func.count(DecisionRow.id))
            .join(DecisionRow, DecisionRow.event_id == EventRow.event_id)
            .where(
                DecisionRow.ts >= period_start,
                DecisionRow.ts < period_end,
                DecisionRow.outcome == "DENY",
                EventRow.action_type.in_(["WEB_REQUEST", "PROXY"]),
                EventRow.action_target.isnot(None),
            )
            .group_by(EventRow.action_target)
            .order_by(func.count(DecisionRow.id).desc())
            .limit(10)
        )
        top_domains_result = await session.execute(subq)
        top_blocked_domains = [row[0] for row in top_domains_result.fetchall() if row[0]]

        # Top policy hits (we store as JSON array; for MVP count by decision)
        policy_hits_result = await session.execute(
            select(DecisionRow.policy_hits)
            .where(DecisionRow.ts >= period_start, DecisionRow.ts < period_end)
            .where(DecisionRow.policy_hits.isnot(None))
        )
        hit_counts: dict[str, int] = {}
        for (raw,) in policy_hits_result.fetchall():
            if not raw:
                continue
            try:
                import json
                hits = json.loads(raw)
                for h in hits if isinstance(hits, list) else [hits]:
                    hit_counts[str(h)] = hit_counts.get(str(h), 0) + 1
            except Exception:
                pass
        top_policy_hits = sorted(hit_counts.items(), key=lambda x: -x[1])[:10]

        # Top actors (by event count)
        actor_counts = await session.execute(
            select(EventRow.actor_agent_id, func.count(EventRow.id))
            .where(EventRow.ts >= period_start, EventRow.ts < period_end)
            .where(EventRow.actor_agent_id.isnot(None))
            .group_by(EventRow.actor_agent_id)
            .order_by(func.count(EventRow.id).desc())
            .limit(10)
        )
        top_actors = [row[0] for row in actor_counts.fetchall() if row[0]]

        summary_dict: dict[str, Any] = {
            "by_outcome": by_outcome,
            "top_blocked_domains": top_blocked_domains,
            "top_policy_hits": top_policy_hits,
            "top_actors": top_actors,
        }
        import json
        summary_str = json.dumps(summary_dict)

        report_id = f"report-{period_end.strftime('%Y%m%d-%H%M')}"
        row = DailyReportRow(
            report_id=report_id,
            period_start=period_start,
            period_end=period_end,
            summary=summary_str,
        )
        session.add(row)
        await session.flush()
        return row

    async def get_latest_report(
        self, session: AsyncSession
    ) -> Optional[DailyReportRow]:
        """Return most recent daily report."""
        q = (
            select(DailyReportRow)
            .order_by(DailyReportRow.period_end.desc())
            .limit(1)
        )
        result = await session.execute(q)
        return result.scalar_one_or_none()
