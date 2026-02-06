"""Initial schema: events, decisions, review_items, policy_versions.

Revision ID: 001
Revises:
Create Date: 2025-02-05

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(64), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(64), nullable=False),
        sa.Column("actor_agent_id", sa.String(128), nullable=True),
        sa.Column("actor_run_id", sa.String(128), nullable=True),
        sa.Column("actor_user", sa.String(128), nullable=True),
        sa.Column("action_type", sa.String(64), nullable=False),
        sa.Column("action_verb", sa.String(64), nullable=True),
        sa.Column("action_target", sa.String(512), nullable=True),
        sa.Column("action_params", sa.Text(), nullable=True),
        sa.Column("context_trace_id", sa.String(128), nullable=True),
        sa.Column("context_parent_event_id", sa.String(64), nullable=True),
        sa.Column("context_risk_hints", sa.Text(), nullable=True),
        sa.Column("context_content_hash", sa.String(128), nullable=True),
        sa.Column("context_content_preview", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_events_event_id", "events", ["event_id"], unique=True)
    op.create_index("ix_events_ts", "events", ["ts"])
    op.create_index("ix_events_source", "events", ["source"])
    op.create_index("ix_events_action_type", "events", ["action_type"])

    op.create_table(
        "decisions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("decision_id", sa.String(64), nullable=False),
        sa.Column("event_id", sa.String(64), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("policy_hits", sa.Text(), nullable=True),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("enforcement_type", sa.String(64), nullable=True),
        sa.Column("enforcement_details", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["event_id"], ["events.event_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_decisions_decision_id", "decisions", ["decision_id"], unique=True)
    op.create_index("ix_decisions_ts", "decisions", ["ts"])
    op.create_index("ix_decisions_event_id", "decisions", ["event_id"])
    op.create_index("ix_decisions_outcome", "decisions", ["outcome"])

    op.create_table(
        "review_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(64), nullable=False),
        sa.Column("decision_id", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("payload_preview", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_review_items_event_id", "review_items", ["event_id"])
    op.create_index("ix_review_items_decision_id", "review_items", ["decision_id"])
    op.create_index("ix_review_items_status", "review_items", ["status"])

    op.create_table(
        "policy_versions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("version", sa.String(64), nullable=False),
        sa.Column("config_hash", sa.String(128), nullable=False),
        sa.Column("loaded_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_policy_versions_version", "policy_versions", ["version"])

    op.create_table(
        "daily_reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("report_id", sa.String(64), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_daily_reports_report_id", "daily_reports", ["report_id"], unique=True)
    op.create_index("ix_daily_reports_period_end", "daily_reports", ["period_end"])


def downgrade() -> None:
    op.drop_table("daily_reports")
    op.drop_table("policy_versions")
    op.drop_table("review_items")
    op.drop_table("decisions")
    op.drop_table("events")
