import enum
import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Date, Enum, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.run import PipelineRun
    from app.models.score import RoleScore
    from app.models.signal import RoleSignal


class WorkMode(enum.StrEnum):
    remote = "remote"
    hybrid = "hybrid"
    onsite = "onsite"
    unknown = "unknown"


class FitVerdict(enum.StrEnum):
    strong_fit = "strong_fit"
    worth_exploring = "worth_exploring"
    weak_fit = "weak_fit"
    skip = "skip"
    blocked = "blocked"


class Role(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "roles"

    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("pipeline_runs.id"), nullable=False)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    location_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    work_mode: Mapped[WorkMode] = mapped_column(
        Enum(WorkMode, name="work_mode", native_enum=False), default=WorkMode.unknown, nullable=False
    )
    seniority_level: Mapped[str | None] = mapped_column(String(80), nullable=True)

    jd_summary: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    responsibilities: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    required_skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    nice_to_have_skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), default="career_page", nullable=False)
    posted_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    age_days: Mapped[int | None] = mapped_column(Integer, nullable=True)

    verdict: Mapped[FitVerdict] = mapped_column(
        Enum(FitVerdict, name="fit_verdict", native_enum=False), default=FitVerdict.skip, nullable=False
    )

    run: Mapped["PipelineRun"] = relationship(back_populates="roles")
    company: Mapped["Company"] = relationship(back_populates="roles")
    signal: Mapped["RoleSignal"] = relationship(
        back_populates="role", uselist=False, cascade="all, delete-orphan"
    )
    score: Mapped["RoleScore"] = relationship(
        back_populates="role", uselist=False, cascade="all, delete-orphan"
    )
