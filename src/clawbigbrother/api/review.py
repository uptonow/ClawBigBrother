"""Review queue: list items, approve, reject."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from clawbigbrother.api.deps import get_db
from clawbigbrother.db.models import ReviewItemRow

router = APIRouter(prefix="/review", tags=["review"])


class ReviewItem(BaseModel):
    """Review queue item for API."""

    id: int
    event_id: str
    decision_id: str
    status: str
    payload_preview: str | None
    created_at: str


class ReviewListResponse(BaseModel):
    """List of review items."""

    items: list[ReviewItem]
    total: int


@router.get("/items", response_model=ReviewListResponse)
async def list_review_items(
    status: str = "pending",
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> ReviewListResponse:
    """Return pending (or filtered) review items."""
    q = (
        select(ReviewItemRow)
        .where(ReviewItemRow.status == status)
        .order_by(ReviewItemRow.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(q)
    rows = result.scalars().all()
    items = [
        ReviewItem(
            id=r.id,
            event_id=r.event_id,
            decision_id=r.decision_id,
            status=r.status,
            payload_preview=r.payload_preview,
            created_at=r.created_at.isoformat() if r.created_at else "",
        )
        for r in rows
    ]
    count_result = await db.execute(
        select(func.count(ReviewItemRow.id)).where(ReviewItemRow.status == status)
    )
    total = count_result.scalar() or 0
    return ReviewListResponse(items=items, total=total)


class ApproveRejectResponse(BaseModel):
    """Response for approve/reject."""

    id: int
    status: str
    message: str


@router.post("/{item_id}/approve", response_model=ApproveRejectResponse)
async def approve_review_item(
    item_id: int,
    db: AsyncSession = Depends(get_db),
) -> ApproveRejectResponse:
    """Approve item: mark as approved, trigger re-processing (stub: just mark)."""
    result = await db.execute(select(ReviewItemRow).where(ReviewItemRow.id == item_id))
    row = result.scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Review item not found")
    if row.status != "pending":
        raise HTTPException(status_code=400, detail=f"Item already {row.status}")
    from datetime import datetime, timezone
    row.status = "approved"
    row.reviewed_at = datetime.now(timezone.utc)
    row.reviewed_by = "api"
    return ApproveRejectResponse(
        id=row.id,
        status=row.status,
        message="Approved; event may be re-processed as allowed.",
    )


@router.post("/{item_id}/reject", response_model=ApproveRejectResponse)
async def reject_review_item(
    item_id: int,
    db: AsyncSession = Depends(get_db),
) -> ApproveRejectResponse:
    """Reject item: mark as rejected."""
    result = await db.execute(select(ReviewItemRow).where(ReviewItemRow.id == item_id))
    row = result.scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Review item not found")
    if row.status != "pending":
        raise HTTPException(status_code=400, detail=f"Item already {row.status}")
    from datetime import datetime, timezone
    row.status = "rejected"
    row.reviewed_at = datetime.now(timezone.utc)
    row.reviewed_by = "api"
    return ApproveRejectResponse(
        id=row.id,
        status=row.status,
        message="Rejected.",
    )
