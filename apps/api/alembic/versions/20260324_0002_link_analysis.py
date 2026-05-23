"""link analysis schema

Revision ID: 20260324_0002
Revises: 20260324_0001
Create Date: 2026-03-24 16:40:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "20260324_0002"
down_revision: str | None = "20260324_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "link_analyses",
        sa.Column("source_url", sa.String(length=1000), nullable=False),
        sa.Column("normalized_url", sa.String(length=1000), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "running",
                "completed",
                "failed",
                name="link_analysis_status",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("current_stage", sa.String(length=64), nullable=False),
        sa.Column("progress_percent", sa.Float(), nullable=False),
        sa.Column("stage_notes", sa.String(length=500), nullable=True),
        sa.Column("vendor", sa.String(length=64), nullable=True),
        sa.Column(
            "fetch_strategy",
            sa.Enum(
                "ats_parser",
                "static_fetch",
                "browser_fallback",
                name="fetch_strategy",
                native_enum=False,
            ),
            nullable=True,
        ),
        sa.Column("target_persona_override", sa.String(length=120), nullable=True),
        sa.Column(
            "verdict",
            sa.Enum(
                "strong_fit",
                "worth_exploring",
                "weak_fit",
                "skip",
                "blocked",
                "needs_review",
                name="link_verdict",
                native_enum=False,
            ),
            nullable=True,
        ),
        sa.Column("score_band", sa.String(length=64), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column(
            "disagreement_level",
            sa.Enum(
                "low",
                "medium",
                "high",
                name="disagreement_level",
                native_enum=False,
            ),
            nullable=True,
        ),
        sa.Column(
            "recommended_next_action",
            sa.Enum(
                "apply_now",
                "apply_with_reframing",
                "monitor",
                "skip",
                "needs_review",
                name="recommended_action",
                native_enum=False,
            ),
            nullable=True,
        ),
        sa.Column("why_fit_summary", sa.Text(), nullable=True),
        sa.Column("why_not_summary", sa.Text(), nullable=True),
        sa.Column("top_strengths", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("blocking_risks", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("key_questions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("recommended_steps", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_link_analyses")),
    )

    op.create_table(
        "normalized_job_postings",
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("vendor", sa.String(length=64), nullable=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("company", sa.String(length=180), nullable=False),
        sa.Column("location", sa.String(length=180), nullable=True),
        sa.Column("work_mode", sa.String(length=64), nullable=True),
        sa.Column("employment_type", sa.String(length=64), nullable=True),
        sa.Column("seniority", sa.String(length=64), nullable=True),
        sa.Column("compensation_text", sa.String(length=250), nullable=True),
        sa.Column("posted_at_raw", sa.String(length=120), nullable=True),
        sa.Column("jd_summary", sa.Text(), nullable=True),
        sa.Column("responsibilities", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("required_skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("preferred_skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("extraction_confidence", sa.Float(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["analysis_id"],
            ["link_analyses.id"],
            name=op.f("fk_normalized_job_postings_analysis_id_link_analyses"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_normalized_job_postings")),
        sa.UniqueConstraint("analysis_id", name=op.f("uq_normalized_job_postings_analysis_id")),
    )

    op.create_table(
        "analysis_evidence",
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("kind", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=140), nullable=False),
        sa.Column("snippet", sa.Text(), nullable=False),
        sa.Column("source_locator", sa.String(length=255), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["analysis_id"],
            ["link_analyses.id"],
            name=op.f("fk_analysis_evidence_analysis_id_link_analyses"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analysis_evidence")),
    )

    op.create_table(
        "council_runs",
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("protocol", sa.String(length=64), nullable=False),
        sa.Column("models_used", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("chairman_model", sa.String(length=140), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column(
            "disagreement_level",
            sa.Enum(
                "low",
                "medium",
                "high",
                name="council_disagreement_level",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("consensus_summary", sa.Text(), nullable=True),
        sa.Column("dissent_summary", sa.Text(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("raw_result", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["analysis_id"],
            ["link_analyses.id"],
            name=op.f("fk_council_runs_analysis_id_link_analyses"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_council_runs")),
        sa.UniqueConstraint("analysis_id", name=op.f("uq_council_runs_analysis_id")),
    )

    op.create_table(
        "council_ballots",
        sa.Column("council_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_label", sa.String(length=80), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("model", sa.String(length=120), nullable=False),
        sa.Column("stance", sa.String(length=64), nullable=True),
        sa.Column("fit_score", sa.Float(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("reasoning_summary", sa.Text(), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["council_run_id"],
            ["council_runs.id"],
            name=op.f("fk_council_ballots_council_run_id_council_runs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_council_ballots")),
    )

    op.create_table(
        "persona_recommendations",
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("why_this_persona", sa.Text(), nullable=False),
        sa.Column("fit_delta_vs_primary", sa.Float(), nullable=False),
        sa.Column("required_signals", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("missing_signals", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("resume_reframing", sa.Text(), nullable=False),
        sa.Column("interview_angle", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["analysis_id"],
            ["link_analyses.id"],
            name=op.f("fk_persona_recommendations_analysis_id_link_analyses"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_persona_recommendations")),
    )


def downgrade() -> None:
    op.drop_table("persona_recommendations")
    op.drop_table("council_ballots")
    op.drop_table("council_runs")
    op.drop_table("analysis_evidence")
    op.drop_table("normalized_job_postings")
    op.drop_table("link_analyses")
