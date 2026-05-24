import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class CompanyLeadSourceType(enum.StrEnum):
    news = "news"
    reddit = "reddit"
    community = "community"
    official_portal = "official_portal"
    manual = "manual"


class CompanyLeadStatus(enum.StrEnum):
    new = "new"
    researching = "researching"
    role_found = "role_found"
    promoted = "promoted"
    archived = "archived"


class CompanyLead(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "company_leads"

    company_name: Mapped[str] = mapped_column(String(180), nullable=False)
    signal_title: Mapped[str] = mapped_column(String(240), nullable=False)
    signal_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    source_type: Mapped[CompanyLeadSourceType] = mapped_column(
        Enum(CompanyLeadSourceType, name="company_lead_source_type", native_enum=False),
        nullable=False,
    )
    confidence: Mapped[float] = mapped_column(Float, default=0.35, nullable=False)
    status: Mapped[CompanyLeadStatus] = mapped_column(
        Enum(CompanyLeadStatus, name="company_lead_status", native_enum=False),
        default=CompanyLeadStatus.new,
        nullable=False,
    )
    career_page_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    opportunity_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("opportunities.id", ondelete="SET NULL"),
        nullable=True,
    )

    opportunity = relationship("Opportunity")
