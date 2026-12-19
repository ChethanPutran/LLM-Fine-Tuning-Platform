"""Data pipelines (d21 "DataPipeline", D22 §3.3): ``pipeline_definitions.kind`` and the ``data_previews`` cache.

A data pipeline is a saved pipeline document of kind ``data``; the existing saved pipelines are ``training``. A preview
runs the data graph on a sample and is cached here until ``expires_at``.

Revision ID: 0015
Revises: 0012
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("pipeline_definitions") as batch:
        batch.add_column(sa.Column("kind", sa.String(16), nullable=False, server_default="training"))
    op.create_index("ix_pipeline_definitions_project_kind", "pipeline_definitions", ["project_id", "kind"])
    op.create_table(
        "data_previews",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "pipeline_id",
            sa.String(32),
            sa.ForeignKey("pipeline_definitions.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("pipeline_revision", sa.Integer, nullable=False),
        sa.Column("node_id", sa.String(128), nullable=False),
        sa.Column("sampled_rows", sa.Integer, nullable=False),
        sa.Column("result", sa.JSON, nullable=False),
        sa.Column("files_dir", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )


def downgrade() -> None:
    op.drop_table("data_previews")
    op.drop_index("ix_pipeline_definitions_project_kind", table_name="pipeline_definitions")
    with op.batch_alter_table("pipeline_definitions") as batch:
        batch.drop_column("kind")
