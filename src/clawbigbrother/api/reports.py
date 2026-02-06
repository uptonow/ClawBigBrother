"""Reports: latest daily report."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from clawbigbrother.api.deps import get_db
from clawbigbrother.services.report_service import ReportService
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportResponse(BaseModel):
    """Daily report for API."""

    report_id: str
    period_start: str
    period_end: str
    summary: dict | None
    created_at: str


@router.get("/latest", response_model=ReportResponse | None)
async def get_latest_report(
    db: AsyncSession = Depends(get_db),
) -> ReportResponse | None:
    """Return most recent daily report."""
    service = ReportService()
    row = await service.get_latest_report(db)
    if not row:
        return None
    import json
    summary = json.loads(row.summary) if row.summary else None
    return ReportResponse(
        report_id=row.report_id,
        period_start=row.period_start.isoformat() if row.period_start else "",
        period_end=row.period_end.isoformat() if row.period_end else "",
        summary=summary,
        created_at=row.created_at.isoformat() if row.created_at else "",
    )
