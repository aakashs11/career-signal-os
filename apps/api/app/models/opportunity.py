import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base
from app.models.link_analysis import DisagreementLevel, RecommendedAction
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class OpportunitySourceKind(enum.StrEnum):
    manual_link = "manual_link"
    market_scan = "market_scan"
    imported_history = "imported_history"


class OpportunityWorkflowStatus(enum.StrEnum):
    new = "new"
    reviewing = "reviewing"
    resume_in_progress = "resume_in_progress"
    ready_to_apply = "ready_to_apply"
    applied = "applied"
    archived = "archived"


class OpportunityAnalysisKind(enum.StrEnum):
    link = "link"
    batch = "batch"


class SourceValidationStatus(enum.StrEnum):
    pending = "pending"
    validated = "validated"
    broken = "broken"
    synthetic = "synthetic"


class OpportunityOriginType(enum.StrEnum):
    link_analysis = "link_analysis"
    batch_role = "batch_role"
    manual = "manual"
    market_scan = "market_scan"


class ApplicationStatus(enum.StrEnum):
    not_started = "not_started"
    deciding = "deciding"
    tailoring_resume = "tailoring_resume"
    ready_to_apply = "ready_to_apply"
    applied = "applied"
    interviewing = "interviewing"
    rejected = "rejected"
    archived = "archived"


class Opportunity(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "opportunities"

    title: Mapped[str] = mapped_column(String(220), nullable=False)
    company_name: Mapped[str] = mapped_column(String(180), nullable=False)
    location: Mapped[str | None] = mapped_column(String(180), nullable=True)
    work_mode: Mapped[str | None] = mapped_column(String(64), nullable=True)
    normalized_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_display_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    resolved_source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_vendor: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_validation_status: Mapped[SourceValidationStatus] = mapped_column(
        Enum(SourceValidationStatus, name="source_validation_status", native_enum=False),
        default=SourceValidationStatus.pending,
        nullable=False,
    )
    source_http_status: Mapped[int | None] = mapped_column(nullable=True)
    source_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_kind: Mapped[OpportunitySourceKind] = mapped_column(
        Enum(OpportunitySourceKind, name="opportunity_source_kind", native_enum=False),
        default=OpportunitySourceKind.manual_link,
        nullable=False,
    )
    workflow_status: Mapped[OpportunityWorkflowStatus] = mapped_column(
        Enum(OpportunityWorkflowStatus, name="opportunity_workflow_status", native_enum=False),
        default=OpportunityWorkflowStatus.new,
        nullable=False,
    )
    fit_verdict: Mapped[str | None] = mapped_column(String(64), nullable=True)
    score_band: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    disagreement_level: Mapped[DisagreementLevel | None] = mapped_column(
        Enum(DisagreementLevel, name="opportunity_disagreement_level", native_enum=False),
        nullable=True,
    )
    recommended_action: Mapped[RecommendedAction | None] = mapped_column(
        Enum(RecommendedAction, name="opportunity_recommended_action", native_enum=False),
        nullable=True,
    )
    why_fit_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    why_not_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    primary_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("resume_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    latest_analysis_kind: Mapped[OpportunityAnalysisKind | None] = mapped_column(
        Enum(OpportunityAnalysisKind, name="opportunity_analysis_kind", native_enum=False),
        nullable=True,
    )
    latest_analysis_ref_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)

    sources: Mapped[list["OpportunitySource"]] = relationship(
        back_populates="opportunity",
        cascade="all, delete-orphan",
    )
    application_record: Mapped["ApplicationRecord | None"] = relationship(
        back_populates="opportunity",
        uselist=False,
        cascade="all, delete-orphan",
    )


class OpportunitySource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "opportunity_sources"

    opportunity_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("opportunities.id", ondelete="CASCADE"),
        nullable=False,
    )
    origin_type: Mapped[OpportunityOriginType] = mapped_column(
        Enum(OpportunityOriginType, name="opportunity_origin_type", native_enum=False),
        nullable=False,
    )
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    source_label: Mapped[str | None] = mapped_column(String(180), nullable=True)
    vendor: Mapped[str | None] = mapped_column(String(64), nullable=True)
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("pipeline_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    role_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("roles.id", ondelete="SET NULL"),
        nullable=True,
    )
    link_analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("link_analyses.id", ondelete="SET NULL"),
        nullable=True,
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    raw_metadata: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)

    opportunity: Mapped[Opportunity] = relationship(back_populates="sources")


class ApplicationRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "application_records"

    opportunity_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("opportunities.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus, name="application_status", native_enum=False),
        default=ApplicationStatus.not_started,
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_step: Mapped[str | None] = mapped_column(String(500), nullable=True)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_contact_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    contact_log: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list, nullable=False)

    opportunity: Mapped[Opportunity] = relationship(back_populates="application_record")
