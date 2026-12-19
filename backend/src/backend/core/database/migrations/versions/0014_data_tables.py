"""Data tables (D22 §3.2): labeling tasks, their items, annotations and skips; storage connections; Hub imports.

Revision ID: 0014
Revises: 0012
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "labeling_tasks",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False, index=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("dataset_id", sa.String(32), nullable=False),
        sa.Column("dataset_version", sa.String(16), nullable=False),
        sa.Column("task_label", sa.String(128), nullable=False),
        sa.Column("classes", sa.JSON, nullable=False),
        sa.Column("tools", sa.JSON, nullable=False),
        sa.Column("tool_keys", sa.JSON, nullable=False),
        sa.Column("class_noun", sa.String(64), nullable=True),
        sa.Column("queue_order", sa.String(16), nullable=False),
        sa.Column("suggestion_model", sa.Text, nullable=True),
        sa.Column("created_by_id", sa.String(255), nullable=False),
        sa.Column("created_by_name", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "labeling_items",
        sa.Column("task_id", sa.String(32), sa.ForeignKey("labeling_tasks.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("item_id", sa.String(255), primary_key=True),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("file_name", sa.String(512), nullable=False),
        sa.Column("width", sa.Integer, nullable=True),
        sa.Column("height", sa.Integer, nullable=True),
        sa.Column("metadata", sa.JSON, nullable=False),
        sa.Column("suggestion", sa.JSON, nullable=True),
    )
    op.create_index("ix_labeling_items_task_position", "labeling_items", ["task_id", "position"])
    op.create_table(
        "annotations",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("task_id", sa.String(32), nullable=False),
        sa.Column("item_id", sa.String(255), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("user_name", sa.String(255), nullable=False),
        sa.Column("label", sa.String(128), nullable=False),
        sa.Column("boxes", sa.JSON, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["task_id", "item_id"], ["labeling_items.task_id", "labeling_items.item_id"], ondelete="CASCADE"
        ),
    )
    op.create_index("ix_annotations_task_item", "annotations", ["task_id", "item_id"])
    op.create_table(
        "labeling_skips",
        sa.Column("task_id", sa.String(32), primary_key=True),
        sa.Column("item_id", sa.String(255), primary_key=True),
        sa.Column("user_id", sa.String(255), primary_key=True),
        sa.Column("skipped_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["task_id", "item_id"], ["labeling_items.task_id", "labeling_items.item_id"], ondelete="CASCADE"
        ),
    )
    op.create_table(
        "storage_connections",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False, index=True),
        sa.Column("provider_id", sa.String(32), nullable=False),
        sa.Column("uri", sa.Text, nullable=False),
        sa.Column("access", sa.String(16), nullable=False),
        sa.Column("secret_name", sa.String(128), nullable=True),
        sa.Column("created_by_id", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "dataset_imports",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("project_id", sa.String(64), nullable=False),
        sa.Column("provider_id", sa.String(32), nullable=False),
        sa.Column("ref", sa.String(255), nullable=False),
        sa.Column("config", sa.String(128), nullable=True),
        sa.Column("splits", sa.JSON, nullable=False),
        sa.Column("dataset_id", sa.String(32), nullable=True),
        sa.Column("dataset_version", sa.String(16), nullable=True),
        sa.Column("job_id", sa.String(64), nullable=False, index=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_dataset_imports_project_provider_ref", "dataset_imports", ["project_id", "provider_id", "ref"])


def downgrade() -> None:
    op.drop_index("ix_dataset_imports_project_provider_ref", table_name="dataset_imports")
    op.drop_table("dataset_imports")
    op.drop_table("storage_connections")
    op.drop_table("labeling_skips")
    op.drop_index("ix_annotations_task_item", table_name="annotations")
    op.drop_table("annotations")
    op.drop_index("ix_labeling_items_task_position", table_name="labeling_items")
    op.drop_table("labeling_items")
    op.drop_table("labeling_tasks")
