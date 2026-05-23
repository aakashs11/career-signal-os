"""source validation metadata for opportunities

Revision ID: 20260325_0004
Revises: 20260324_0003
Create Date: 2026-03-25 14:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260325_0004"
down_revision: str | None = "20260324_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("opportunities", sa.Column("resolved_source_url", sa.String(length=1000), nullable=True))
    op.add_column(
        "opportunities",
        sa.Column(
            "source_validation_status",
            sa.Enum(
                "pending",
                "validated",
                "broken",
                "synthetic",
                name="source_validation_status",
                native_enum=False,
            ),
            server_default="pending",
            nullable=False,
        ),
    )
    op.add_column("opportunities", sa.Column("source_http_status", sa.Integer(), nullable=True))
    op.add_column("opportunities", sa.Column("source_checked_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("opportunities", sa.Column("source_error", sa.String(length=500), nullable=True))

    op.execute(
        """
        UPDATE opportunities
        SET
          resolved_source_url = COALESCE(normalized_url, source_display_url),
          source_validation_status = CASE
            WHEN source_kind = 'market_scan' THEN 'synthetic'
            ELSE 'pending'
          END
        """
    )
    op.alter_column("opportunities", "source_validation_status", server_default=None)


def downgrade() -> None:
    op.drop_column("opportunities", "source_error")
    op.drop_column("opportunities", "source_checked_at")
    op.drop_column("opportunities", "source_http_status")
    op.drop_column("opportunities", "source_validation_status")
    op.drop_column("opportunities", "resolved_source_url")
