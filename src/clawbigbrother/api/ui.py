"""Minimal HTML UI: dashboard and review page."""

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from clawbigbrother.api.deps import get_db
from clawbigbrother.db.models import EventRow, DecisionRow, ReviewItemRow

router = APIRouter(prefix="/ui", tags=["ui"])


def _html_wrapper(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>{title}</title>
<style>
  body {{ font-family: system-ui,sans-serif; margin: 1rem 2rem; }}
  table {{ border-collapse: collapse; }}
  th, td {{ border: 1px solid #ccc; padding: 0.4rem 0.8rem; text-align: left; }}
  th {{ background: #eee; }}
  a {{ color: #06c; }}
  h1 {{ margin-top: 0; }}
</style>
</head>
<body>
  <h1>{title}</h1>
  <nav><a href="/ui">Dashboard</a> | <a href="/ui/review">Review queue</a></nav>
  {body}
</body>
</html>"""


@router.get("", response_class=HTMLResponse)
async def ui_dashboard(db: AsyncSession = Depends(get_db)) -> HTMLResponse:
    """Dashboard: totals + last 50 events."""
    total_events = await db.execute(select(func.count(EventRow.id)))
    total_decisions = await db.execute(select(func.count(DecisionRow.id)))
    by_outcome = await db.execute(
        select(DecisionRow.outcome, func.count(DecisionRow.id)).group_by(DecisionRow.outcome)
    )
    outcome_rows = by_outcome.fetchall()
    events_q = (
        select(EventRow)
        .order_by(EventRow.ts.desc())
        .limit(50)
    )
    events_result = await db.execute(events_q)
    events = events_result.scalars().all()

    outcome_table = "".join(
        f"<tr><td>{o}</td><td>{c}</td></tr>" for o, c in outcome_rows
    )
    events_table = "".join(
        f"<tr><td>{e.event_id}</td><td>{e.ts}</td><td>{e.source}</td><td>{e.action_type}</td></tr>"
        for e in events
    )
    body = f"""
  <h2>Totals</h2>
  <p>Events: {total_events.scalar() or 0} | Decisions: {total_decisions.scalar() or 0}</p>
  <h3>By outcome</h3>
  <table><tr><th>Outcome</th><th>Count</th></tr>{outcome_table}</table>
  <h2>Last 50 events</h2>
  <table><tr><th>Event ID</th><th>Time</th><th>Source</th><th>Action</th></tr>{events_table}</table>
  """
    return HTMLResponse(_html_wrapper("ClawBigBrother Dashboard", body))


@router.get("/review", response_class=HTMLResponse)
async def ui_review(db: AsyncSession = Depends(get_db)) -> HTMLResponse:
    """Pending review items."""
    q = (
        select(ReviewItemRow)
        .where(ReviewItemRow.status == "pending")
        .order_by(ReviewItemRow.created_at.desc())
        .limit(100)
    )
    result = await db.execute(q)
    items = result.scalars().all()
    rows = "".join(
        f"<tr><td>{r.id}</td><td>{r.event_id}</td><td>{r.decision_id}</td><td>{r.payload_preview[:100] if r.payload_preview else '-'}</td>"
        f"<td><form action=\"/review/{r.id}/approve\" method=\"post\" style=\"display:inline\"><button type=\"submit\">Approve</button></form> "
        f"<form action=\"/review/{r.id}/reject\" method=\"post\" style=\"display:inline\"><button type=\"submit\">Reject</button></form></td></tr>"
        for r in items
    )
    body = f"""
  <h2>Pending review items</h2>
  <table><tr><th>ID</th><th>Event ID</th><th>Decision ID</th><th>Preview</th><th>Actions</th></tr>{rows}</table>
  """
    return HTMLResponse(_html_wrapper("Review Queue", body))
