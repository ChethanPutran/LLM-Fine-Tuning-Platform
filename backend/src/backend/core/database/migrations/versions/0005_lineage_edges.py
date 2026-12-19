"""Lineage edges between run inputs and outputs (ISS-0004, d16 §3).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-18
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "lineage_edges",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("execution_id", sa.String(64), nullable=False, index=True),
        sa.Column("node_id", sa.String(128), nullable=False),
        sa.Column("src_kind", sa.String(64), nullable=False),
        sa.Column("src_uri", sa.Text, nullable=False),
        sa.Column("dst_kind", sa.String(64), nullable=False),
        sa.Column("dst_uri", sa.Text, nullable=False),
        sa.Column("relation", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_lineage_edges_src_uri", "lineage_edges", ["src_uri"], mysql_length=255)
    op.create_index("ix_lineage_edges_dst_uri", "lineage_edges", ["dst_uri"], mysql_length=255)
    _backfill()


def _backfill() -> None:
    """Edges for runs stored before this revision, from their snapshots (the same rule new runs use)."""
    from backend.core.pipeline_engine.run_store import step_lineage

    bind = op.get_bind()
    edges = sa.table(
        "lineage_edges",
        sa.column("execution_id"),
        sa.column("node_id"),
        sa.column("src_kind"),
        sa.column("src_uri"),
        sa.column("dst_kind"),
        sa.column("dst_uri"),
        sa.column("relation"),
        sa.column("created_at"),
    )
    rows = []
    now = datetime.now(UTC)
    for execution_id, snapshot in bind.execute(sa.text("select execution_id, snapshot from pipeline_runs")):
        data = json.loads(snapshot) if isinstance(snapshot, str) else snapshot or {}
        for step in data.get("steps") or []:
            if step.get("status") != "completed" or not step.get("node_id"):
                continue
            for src_kind, src, dst_kind, dst, relation in step_lineage(step):
                rows.append(
                    {
                        "execution_id": execution_id,
                        "node_id": str(step["node_id"])[:128],
                        "src_kind": src_kind,
                        "src_uri": src,
                        "dst_kind": dst_kind,
                        "dst_uri": dst,
                        "relation": relation,
                        "created_at": now,
                    }
                )
    if rows:
        op.bulk_insert(edges, rows)


def downgrade() -> None:
    op.drop_index("ix_lineage_edges_dst_uri", table_name="lineage_edges")
    op.drop_index("ix_lineage_edges_src_uri", table_name="lineage_edges")
    op.drop_table("lineage_edges")
