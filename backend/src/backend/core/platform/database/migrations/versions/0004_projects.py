"""Projects, project members, and the project of each run (ISS-0045, d16 §3, d17 §9.2).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-18
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_PROJECT = "default"


def upgrade() -> None:
    projects = op.create_table(
        "projects",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(255), nullable=True),
    )
    op.create_table(
        "project_members",
        sa.Column("project_id", sa.String(64), sa.ForeignKey("projects.id"), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), primary_key=True, index=True),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
    )
    # Everything made before projects existed belongs to the shared default project.
    op.bulk_insert(
        projects,
        [
            {
                "id": DEFAULT_PROJECT,
                "name": "Default",
                "description": "Shared by every user, with their platform role",
                "created_at": datetime.now(UTC),
                "created_by": None,
            }
        ],
    )
    with op.batch_alter_table("pipeline_runs") as batch:
        batch.add_column(sa.Column("project_id", sa.String(64), nullable=False, server_default=DEFAULT_PROJECT))
        batch.create_index("ix_pipeline_runs_project_id", ["project_id"])


def downgrade() -> None:
    with op.batch_alter_table("pipeline_runs") as batch:
        batch.drop_index("ix_pipeline_runs_project_id")
        batch.drop_column("project_id")
    op.drop_table("project_members")
    op.drop_table("projects")
