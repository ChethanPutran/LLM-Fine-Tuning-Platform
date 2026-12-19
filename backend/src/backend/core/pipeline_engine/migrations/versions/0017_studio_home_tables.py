"""Studio and home tables (D22 §3.5): model import analyses (with a TTL), automations and their runs, and per-user
preferences (the onboarding dismissal, ISS-0130).

Revision ID: 0017
Revises: 0012
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: str | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "model_import_analyses",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False, index=True),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("model_ref", sa.String(255), nullable=False),
        sa.Column("trust_remote_code", sa.Boolean, nullable=False),
        sa.Column("target_graph_id", sa.String(32), nullable=True),
        sa.Column("result", sa.JSON, nullable=False),
        sa.Column("created_by_id", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )
    op.create_table(
        "automations",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False, index=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("revision", sa.Integer, nullable=False),
        sa.Column("run_as", sa.String(64), nullable=False),
        sa.Column("trigger", sa.JSON, nullable=False),
        sa.Column("conditions", sa.JSON, nullable=False),
        sa.Column("actions", sa.JSON, nullable=False),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_fired_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_id", sa.String(255), nullable=True),
        sa.Column("created_by_name", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "automation_runs",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "automation_id",
            sa.String(32),
            sa.ForeignKey("automations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("trigger_summary", sa.Text, nullable=False),
        sa.Column("execution_id", sa.String(64), nullable=True),
        sa.Column("result", sa.String(16), nullable=False),
        sa.Column("result_text", sa.Text, nullable=False),
        sa.Column("duration_seconds", sa.Float, nullable=True),
    )
    op.create_index("ix_automation_runs_automation_started", "automation_runs", ["automation_id", "started_at"])
    op.create_table(
        "user_preferences",
        sa.Column("subject", sa.String(255), primary_key=True),
        sa.Column("onboarding_dismissed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("preferences", sa.JSON, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("user_preferences")
    op.drop_index("ix_automation_runs_automation_started", table_name="automation_runs")
    op.drop_table("automation_runs")
    op.drop_table("automations")
    op.drop_table("model_import_analyses")
