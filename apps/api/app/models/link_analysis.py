import enum
import uuid

from sqlalchemy import JSON, Enum, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class LinkAnalysisStatus(enum.StrEnum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class FetchStrategy(enum.StrEnum):
    ats_parser = "ats_parser"
    static_fetch = "static_fetch"
    browser_fallback = "browser_fallback"


class LinkVerdict(enum.StrEnum):
    strong_fit = "strong_fit"
    worth_exploring = "worth_exploring"
    weak_fit = "weak_fit"
    skip = "skip"
    blocked = "blocked"
    needs_review = "needs_review"


class RecommendedAction(enum.StrEnum):
    apply_now = "apply_now"
    apply_with_reframing = "apply_with_reframing"
    monitor = "monitor"
    skip = "skip"
    needs_review = "needs_review"


class DisagreementLevel(enum.StrEnum):
    low = "low"
    medium = "medium"
    high = "high"


class LinkAnalysis(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "link_analyses"

    opportunity_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("opportunities.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    normalized_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    status: Mapped[LinkAnalysisStatus] = mapped_column(
        Enum(LinkAnalysisStatus, name="link_analysis_status", native_enum=False),
        default=LinkAnalysisStatus.pending,
        nullable=False,
    )
    current_stage: Mapped[str] = mapped_column(String(64), default="queued", nullable=False)
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    stage_notes: Mapped[str | None] = mapped_column(String(500), nullable=True)

    vendor: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fetch_strategy: Mapped[FetchStrategy | None] = mapped_column(
        Enum(FetchStrategy, name="fetch_strategy", native_enum=False),
        nullable=True,
    )
    target_persona_override: Mapped[str | None] = mapped_column(String(120), nullable=True)

    verdict: Mapped[LinkVerdict | None] = mapped_column(
        Enum(LinkVerdict, name="link_verdict", native_enum=False),
        nullable=True,
    )
    score_band: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    disagreement_level: Mapped[DisagreementLevel | None] = mapped_column(
        Enum(DisagreementLevel, name="disagreement_level", native_enum=False),
        nullable=True,
    )
    recommended_next_action: Mapped[RecommendedAction | None] = mapped_column(
        Enum(RecommendedAction, name="recommended_action", native_enum=False),
        nullable=True,
    )

    why_fit_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    why_not_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    top_strengths: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    blocking_risks: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    key_questions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    recommended_steps: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    posting: Mapped["NormalizedJobPosting | None"] = relationship(
        back_populates="analysis", uselist=False, cascade="all, delete-orphan"
    )
    evidence_items: Mapped[list["AnalysisEvidence"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    council_run: Mapped["CouncilRun | None"] = relationship(
        back_populates="analysis", uselist=False, cascade="all, delete-orphan"
    )
    personas: Mapped[list["PersonaRecommendation"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class NormalizedJobPosting(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "normalized_job_postings"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("link_analyses.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    vendor: Mapped[str | None] = mapped_column(String(64), nullable=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    company: Mapped[str] = mapped_column(String(180), nullable=False)
    location: Mapped[str | None] = mapped_column(String(180), nullable=True)
    work_mode: Mapped[str | None] = mapped_column(String(64), nullable=True)
    employment_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    seniority: Mapped[str | None] = mapped_column(String(64), nullable=True)
    compensation_text: Mapped[str | None] = mapped_column(String(250), nullable=True)
    posted_at_raw: Mapped[str | None] = mapped_column(String(120), nullable=True)
    jd_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    responsibilities: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    required_skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    extraction_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    analysis: Mapped["LinkAnalysis"] = relationship(back_populates="posting")


class AnalysisEvidence(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "analysis_evidence"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("link_analyses.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str] = mapped_column(String(140), nullable=False)
    snippet: Mapped[str] = mapped_column(Text, nullable=False)
    source_locator: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    analysis: Mapped["LinkAnalysis"] = relationship(back_populates="evidence_items")


class CouncilRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "council_runs"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("link_analyses.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    protocol: Mapped[str] = mapped_column(String(64), nullable=False)
    models_used: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list, nullable=False)
    chairman_model: Mapped[str | None] = mapped_column(String(140), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    disagreement_level: Mapped[DisagreementLevel] = mapped_column(
        Enum(DisagreementLevel, name="council_disagreement_level", native_enum=False),
        nullable=False,
    )
    consensus_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    dissent_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    raw_result: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)

    analysis: Mapped["LinkAnalysis"] = relationship(back_populates="council_run")
    ballots: Mapped[list["CouncilBallot"]] = relationship(
        back_populates="council_run", cascade="all, delete-orphan"
    )


class CouncilBallot(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "council_ballots"

    council_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("council_runs.id", ondelete="CASCADE"), nullable=False
    )
    model_label: Mapped[str] = mapped_column(String(80), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    stance: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fit_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    reasoning_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)

    council_run: Mapped["CouncilRun"] = relationship(back_populates="ballots")


class PersonaRecommendation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "persona_recommendations"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("link_analyses.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    why_this_persona: Mapped[str] = mapped_column(Text, nullable=False)
    fit_delta_vs_primary: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    required_signals: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    missing_signals: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    resume_reframing: Mapped[str] = mapped_column(Text, nullable=False)
    interview_angle: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    analysis: Mapped["LinkAnalysis"] = relationship(back_populates="personas")
