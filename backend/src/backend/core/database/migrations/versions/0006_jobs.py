"""Job records, so the Jobs list and job status survive a restart (ISS-0004, d16 §3).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "jobs",
        sa.Column("job_id", sa.String(64), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False, index=True),
        sa.Column("job_type", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, index=True),
        sa.Column("execution_id", sa.String(64), nullable=True, index=True),
        sa.Column("node_id", sa.String(128), nullable=True),
        sa.Column("user_id", sa.String(255), nullable=True),
        sa.Column("progress", sa.Float, nullable=True),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("record", sa.JSON, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("jobs")
