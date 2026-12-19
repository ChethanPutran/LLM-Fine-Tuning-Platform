"""Training tables (d22 §3.1): hyperparameter sweeps and their trials, resource samples of running steps, and
per-project settings (checkpoint retention).

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sweeps",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False, index=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("recipe_id", sa.String(32), nullable=False, index=True),
        sa.Column("recipe_revision", sa.Integer, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("strategy", sa.String(16), nullable=False),
        sa.Column("objective", sa.JSON, nullable=False),
        sa.Column("search_space", sa.JSON, nullable=False),
        sa.Column("pruner", sa.JSON, nullable=False),
        sa.Column("max_trials", sa.Integer, nullable=False),
        sa.Column("parallel_trials", sa.Integer, nullable=False),
        sa.Column("created_by_id", sa.String(255), nullable=False),
        sa.Column("created_by_name", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "sweep_trials",
        sa.Column("sweep_id", sa.String(32), sa.ForeignKey("sweeps.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("number", sa.Integer, primary_key=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("params", sa.JSON, nullable=False),
        sa.Column("epochs_completed", sa.Integer, nullable=False),
        sa.Column("epochs_total", sa.Integer, nullable=False),
        sa.Column("objective_value", sa.Float, nullable=True),
        sa.Column("intermediate_values", sa.JSON, nullable=False),
        sa.Column("execution_id", sa.String(64), nullable=True, index=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "step_resource_samples",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("execution_id", sa.String(64), nullable=False),
        sa.Column("node_id", sa.String(128), nullable=False),
        sa.Column("t", sa.DateTime(timezone=True), nullable=False),
        sa.Column("step", sa.Float, nullable=True),
        sa.Column("gpu_memory_gb", sa.Float, nullable=True),
        sa.Column("gpu_util", sa.Float, nullable=True),
        sa.Column("cpu_percent", sa.Float, nullable=True),
        sa.Column("ram_gb", sa.Float, nullable=True),
    )
    op.create_index(
        "ix_step_resource_samples_execution_node_t", "step_resource_samples", ["execution_id", "node_id", "t"]
    )
    op.create_table(
        "project_settings",
        sa.Column("project_id", sa.String(64), primary_key=True),
        sa.Column("checkpoint_retention", sa.JSON, nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by", sa.String(255), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("project_settings")
    op.drop_index("ix_step_resource_samples_execution_node_t", table_name="step_resource_samples")
    op.drop_table("step_resource_samples")
    op.drop_table("sweep_trials")
    op.drop_table("sweeps")
