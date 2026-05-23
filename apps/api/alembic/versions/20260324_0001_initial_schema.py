"""initial schema

Revision ID: 20260324_0001
Revises:
Create Date: 2026-03-24 14:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "20260324_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "pipeline_runs",
        sa.Column("label", sa.String(length=140), nullable=False),
        sa.Column("status", sa.Enum("pending", "running", "completed", "failed", name="run_status", native_enum=False), nullable=False),
        sa.Column("current_stage", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Float(), nullable=False),
        sa.Column("hard_constraints", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("rubric_weights", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pipeline_runs")),
    )

    op.create_table(
        "companies",
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column("hq_location", sa.String(length=140), nullable=True),
        sa.Column("india_office_location", sa.String(length=140), nullable=True),
        sa.Column("stage", sa.Enum(
            "private",
            "seed",
            "series_a",
            "series_b",
            "series_c",
            "pre_ipo",
            "public",
            "unknown",
            name="company_stage",
            native_enum=False,
        ), nullable=False),
        sa.Column("funding_usd_millions", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("employee_band", sa.String(length=32), nullable=True),
        sa.Column("one_liner", sa.String(length=300), nullable=True),
        sa.Column("relevance_reason", sa.String(length=500), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=False),
        sa.Column("filtered_out", sa.Boolean(), nullable=False),
        sa.Column("filter_reason", sa.String(length=300), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["pipeline_runs.id"], name=op.f("fk_companies_run_id_pipeline_runs")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_companies")),
    )

    op.create_table(
        "roles",
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("company_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("location_city", sa.String(length=100), nullable=True),
        sa.Column("work_mode", sa.Enum("remote", "hybrid", "onsite", "unknown", name="work_mode", native_enum=False), nullable=False),
        sa.Column("seniority_level", sa.String(length=80), nullable=True),
        sa.Column("jd_summary", sa.String(length=2000), nullable=True),
        sa.Column("responsibilities", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("required_skills", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("nice_to_have_skills", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("source_url", sa.String(length=500), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("posted_at", sa.Date(), nullable=True),
        sa.Column("age_days", sa.Integer(), nullable=True),
        sa.Column("verdict", sa.Enum(
            "strong_fit",
            "worth_exploring",
            "weak_fit",
            "skip",
            "blocked",
            name="fit_verdict",
            native_enum=False,
        ), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name=op.f("fk_roles_company_id_companies")),
        sa.ForeignKeyConstraint(["run_id"], ["pipeline_runs.id"], name=op.f("fk_roles_run_id_pipeline_runs")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
    )

    op.create_table(
        "generated_reports",
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("markdown_body", sa.Text(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["pipeline_runs.id"], name=op.f("fk_generated_reports_run_id_pipeline_runs"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_generated_reports")),
        sa.UniqueConstraint("run_id", name=op.f("uq_generated_reports_run_id")),
    )

    op.create_table(
        "role_scores",
        sa.Column("role_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("weighted_score", sa.Float(), nullable=False),
        sa.Column("dimension_scores", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("dimension_reasoning", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("dealbreakers_triggered", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], name=op.f("fk_role_scores_role_id_roles"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_role_scores")),
        sa.UniqueConstraint("role_id", name=op.f("uq_role_scores_role_id")),
    )

    op.create_table(
        "role_signals",
        sa.Column("role_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("compensation_min_lpa", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("compensation_max_lpa", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("compensation_source", sa.String(length=300), nullable=True),
        sa.Column("wlb_signal", sa.Enum("good", "mixed", "poor", "unknown", name="wlb_signal", native_enum=False), nullable=False),
        sa.Column("wlb_notes", sa.String(length=1000), nullable=True),
        sa.Column("ai_team_size_estimate", sa.Integer(), nullable=True),
        sa.Column("ai_team_context", sa.String(length=1000), nullable=True),
        sa.Column("recent_news", sa.String(length=1500), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], name=op.f("fk_role_signals_role_id_roles"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_role_signals")),
        sa.UniqueConstraint("role_id", name=op.f("uq_role_signals_role_id")),
    )

    op.create_index(op.f("ix_companies_name"), "companies", ["name"], unique=False)
    op.create_index(op.f("ix_roles_title"), "roles", ["title"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_roles_title"), table_name="roles")
    op.drop_index(op.f("ix_companies_name"), table_name="companies")

    op.drop_table("role_signals")
    op.drop_table("role_scores")
    op.drop_table("generated_reports")
    op.drop_table("roles")
    op.drop_table("companies")
    op.drop_table("pipeline_runs")
