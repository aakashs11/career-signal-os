"""company leads

Revision ID: 20260524_0006
Revises: 20260523_0005
Create Date: 2026-05-24 00:05:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260524_0006"
down_revision: str | None = "20260523_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "company_leads",
        sa.Column("company_name", sa.String(length=180), nullable=False),
        sa.Column("signal_title", sa.String(length=240), nullable=False),
        sa.Column("signal_summary", sa.Text(), nullable=True),
        sa.Column("source_url", sa.String(length=1000), nullable=False),
        sa.Column(
            "source_type",
            sa.Enum(
                "news",
                "reddit",
                "community",
                "official_portal",
                "manual",
                name="company_lead_source_type",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "new",
                "researching",
                "role_found",
                "promoted",
                "archived",
                name="company_lead_status",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("career_page_url", sa.String(length=1000), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["opportunity_id"], ["opportunities.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("company_leads")
