"""Ship: per-minute deployment metrics, drift scores, alert rules and alerts, rollouts and their stages (D22 §3.4).

Revision ID: 0016
Revises: 0012
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "deployment_metric_buckets",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("deployment_id", sa.String(64), nullable=False),
        sa.Column("model_version", sa.Integer, nullable=True),
        sa.Column("bucket_start", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("requests", sa.Integer, nullable=False),
        sa.Column("errors", sa.Integer, nullable=False),
        sa.Column("latency_hist", sa.JSON, nullable=False),
        sa.Column("latency_p50_ms", sa.Float, nullable=True),
        sa.Column("latency_p95_ms", sa.Float, nullable=True),
        sa.Column("class_counts", sa.JSON, nullable=False),
        sa.UniqueConstraint(
            "deployment_id", "model_version", "bucket_start", name="uq_deployment_metric_buckets_minute"
        ),
    )
    op.create_table(
        "drift_scores",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("deployment_id", sa.String(64), nullable=False),
        sa.Column("input", sa.String(128), nullable=False),
        sa.Column("measure", sa.String(8), nullable=False),
        sa.Column("score", sa.Float, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_drift_scores_deployment_at", "drift_scores", ["deployment_id", "at"])
    op.create_table(
        "alert_rules",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False, index=True),
        sa.Column("deployment_id", sa.String(64), nullable=False, index=True),
        sa.Column("metric", sa.String(32), nullable=False),
        sa.Column("feature", sa.String(128), nullable=True),
        sa.Column("threshold", sa.Float, nullable=False),
        sa.Column("for_minutes", sa.Integer, nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
    )
    op.create_table(
        "deployment_alerts",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False, index=True),
        sa.Column("deployment_id", sa.String(64), nullable=False),
        sa.Column("rule_id", sa.String(32), nullable=True),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_deployment_alerts_deployment_status", "deployment_alerts", ["deployment_id", "status"])
    op.create_table(
        "rollouts",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False, index=True),
        sa.Column("deployment_id", sa.String(64), nullable=False, index=True),
        sa.Column("model_name", sa.String(64), nullable=False),
        sa.Column("baseline_version", sa.Integer, nullable=False),
        sa.Column("candidate_version", sa.Integer, nullable=False),
        sa.Column("strategy", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("candidate_percent", sa.Integer, nullable=False),
        sa.Column("guardrails", sa.JSON, nullable=False),
        sa.Column("rollback_after_minutes", sa.Integer, nullable=True),
        sa.Column("rollback_notifies_team", sa.Boolean, nullable=False),
        sa.Column("keep_baseline_days", sa.Integer, nullable=True),
        sa.Column("started_by", sa.String(255), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "rollout_stages",
        sa.Column("rollout_id", sa.String(32), sa.ForeignKey("rollouts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("position", sa.Integer, primary_key=True),
        sa.Column("percent", sa.Integer, nullable=False),
        sa.Column("soak_minutes", sa.Integer, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("note", sa.Text, nullable=True),
    )


def downgrade() -> None:
    op.drop_table("rollout_stages")
    op.drop_table("rollouts")
    op.drop_index("ix_deployment_alerts_deployment_status", table_name="deployment_alerts")
    op.drop_table("deployment_alerts")
    op.drop_table("alert_rules")
    op.drop_index("ix_drift_scores_deployment_at", table_name="drift_scores")
    op.drop_table("drift_scores")
    op.drop_table("deployment_metric_buckets")
