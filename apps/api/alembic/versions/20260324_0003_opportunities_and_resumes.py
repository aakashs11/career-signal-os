"""opportunity library and resume studio

Revision ID: 20260324_0003
Revises: 20260324_0002
Create Date: 2026-03-24 20:20:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "20260324_0003"
down_revision: str | None = "20260324_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "resume_documents",
        sa.Column("display_name", sa.String(length=180), nullable=False),
        sa.Column("canonical_path", sa.String(length=1000), nullable=False),
        sa.Column("parent_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("linked_opportunity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("template_style", sa.String(length=64), nullable=False),
        sa.Column("latest_pdf_path", sa.String(length=1000), nullable=True),
        sa.Column("file_hash", sa.String(length=128), nullable=False),
        sa.Column("is_archived", sa.Boolean(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["parent_resume_id"], ["resume_documents.id"], name=op.f("fk_resume_documents_parent_resume_id_resume_documents"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resume_documents")),
        sa.UniqueConstraint("canonical_path", name=op.f("uq_resume_documents_canonical_path")),
    )

    op.create_table(
        "candidate_profiles",
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("headline", sa.String(length=240), nullable=False),
        sa.Column("current_role", sa.String(length=180), nullable=False),
        sa.Column("strengths", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("priorities", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("dealbreakers", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("preferred_locations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("default_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["default_resume_id"], ["resume_documents.id"], name=op.f("fk_candidate_profiles_default_resume_id_resume_documents"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_candidate_profiles")),
    )

    op.create_table(
        "opportunities",
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("company_name", sa.String(length=180), nullable=False),
        sa.Column("location", sa.String(length=180), nullable=True),
        sa.Column("work_mode", sa.String(length=64), nullable=True),
        sa.Column("normalized_url", sa.String(length=1000), nullable=True),
        sa.Column("source_display_url", sa.String(length=1000), nullable=False),
        sa.Column("source_vendor", sa.String(length=64), nullable=True),
        sa.Column("source_kind", sa.Enum("manual_link", "market_scan", "imported_history", name="opportunity_source_kind", native_enum=False), nullable=False),
        sa.Column("workflow_status", sa.Enum("new", "reviewing", "resume_in_progress", "ready_to_apply", "applied", "archived", name="opportunity_workflow_status", native_enum=False), nullable=False),
        sa.Column("fit_verdict", sa.String(length=64), nullable=True),
        sa.Column("score_band", sa.String(length=64), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("disagreement_level", sa.Enum("low", "medium", "high", name="opportunity_disagreement_level", native_enum=False), nullable=True),
        sa.Column("recommended_action", sa.Enum("apply_now", "apply_with_reframing", "monitor", "skip", "needs_review", name="opportunity_recommended_action", native_enum=False), nullable=True),
        sa.Column("why_fit_summary", sa.Text(), nullable=True),
        sa.Column("why_not_summary", sa.Text(), nullable=True),
        sa.Column("primary_resume_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("latest_analysis_kind", sa.Enum("link", "batch", name="opportunity_analysis_kind", native_enum=False), nullable=True),
        sa.Column("latest_analysis_ref_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["primary_resume_id"], ["resume_documents.id"], name=op.f("fk_opportunities_primary_resume_id_resume_documents"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_opportunities")),
    )

    op.create_table(
        "application_records",
        sa.Column("opportunity_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.Enum("not_started", "deciding", "tailoring_resume", "ready_to_apply", "applied", "interviewing", "rejected", "archived", name="application_status", native_enum=False), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("next_step", sa.String(length=500), nullable=True),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_contact_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("contact_log", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["opportunity_id"], ["opportunities.id"], name=op.f("fk_application_records_opportunity_id_opportunities"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_application_records")),
        sa.UniqueConstraint("opportunity_id", name=op.f("uq_application_records_opportunity_id")),
    )

    op.create_table(
        "opportunity_sources",
        sa.Column("opportunity_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("origin_type", sa.Enum("link_analysis", "batch_role", "manual", name="opportunity_origin_type", native_enum=False), nullable=False),
        sa.Column("source_url", sa.String(length=1000), nullable=False),
        sa.Column("source_label", sa.String(length=180), nullable=True),
        sa.Column("vendor", sa.String(length=64), nullable=True),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("link_analysis_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("captured_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("raw_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["link_analysis_id"], ["link_analyses.id"], name=op.f("fk_opportunity_sources_link_analysis_id_link_analyses"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["opportunity_id"], ["opportunities.id"], name=op.f("fk_opportunity_sources_opportunity_id_opportunities"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], name=op.f("fk_opportunity_sources_role_id_roles"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["run_id"], ["pipeline_runs.id"], name=op.f("fk_opportunity_sources_run_id_pipeline_runs"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_opportunity_sources")),
    )

    op.create_foreign_key(
        op.f("fk_resume_documents_linked_opportunity_id_opportunities"),
        "resume_documents",
        "opportunities",
        ["linked_opportunity_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.add_column("link_analyses", sa.Column("opportunity_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_foreign_key(
        op.f("fk_link_analyses_opportunity_id_opportunities"),
        "link_analyses",
        "opportunities",
        ["opportunity_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_index(op.f("ix_opportunities_company_name"), "opportunities", ["company_name"], unique=False)
    op.create_index(op.f("ix_opportunities_normalized_url"), "opportunities", ["normalized_url"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_opportunities_normalized_url"), table_name="opportunities")
    op.drop_index(op.f("ix_opportunities_company_name"), table_name="opportunities")
    op.drop_constraint(op.f("fk_link_analyses_opportunity_id_opportunities"), "link_analyses", type_="foreignkey")
    op.drop_column("link_analyses", "opportunity_id")
    op.drop_constraint(op.f("fk_resume_documents_linked_opportunity_id_opportunities"), "resume_documents", type_="foreignkey")
    op.drop_table("opportunity_sources")
    op.drop_table("application_records")
    op.drop_table("opportunities")
    op.drop_table("candidate_profiles")
    op.drop_table("resume_documents")
