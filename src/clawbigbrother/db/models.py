"""SQLAlchemy ORM models for events, decisions, review_items, policy_versions."""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Declarative base for all models."""

    pass


class EventRow(Base):
    """Persisted unified events."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_agent_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    actor_run_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    actor_user: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    action_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    action_verb: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    action_target: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    action_params: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    context_trace_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    context_parent_event_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    context_risk_hints: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    context_content_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    context_content_preview: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    decisions: Mapped[list["DecisionRow"]] = relationship(
        "DecisionRow", back_populates="event", foreign_keys="DecisionRow.event_id"
    )

    __table_args__ = (Index("ix_events_ts", "ts"),)


class DecisionRow(Base):
    """Persisted decisions."""

    __tablename__ = "decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    event_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("events.event_id", ondelete="CASCADE"), nullable=False, index=True
    )
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    policy_hits: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON list
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    enforcement_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    enforcement_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    event: Mapped["EventRow"] = relationship("EventRow", back_populates="decisions")

    __table_args__ = (Index("ix_decisions_ts", "ts"),)


class ReviewItemRow(Base):
    """Items held for manual review."""

    __tablename__ = "review_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    decision_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending", index=True
    )  # pending, approved, rejected
    payload_preview: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class PolicyVersionRow(Base):
    """Policy version / hash for audit."""

    __tablename__ = "policy_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    config_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    loaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class DailyReportRow(Base):
    """Daily security report summary."""

    __tablename__ = "daily_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
