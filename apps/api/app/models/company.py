import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, ForeignKey, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.role import Role
    from app.models.run import PipelineRun


class CompanyStage(enum.StrEnum):
    private = "private"
    seed = "seed"
    series_a = "series_a"
    series_b = "series_b"
    series_c = "series_c"
    pre_ipo = "pre_ipo"
    public = "public"
    unknown = "unknown"


class Company(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "companies"

    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("pipeline_runs.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    hq_location: Mapped[str | None] = mapped_column(String(140), nullable=True)
    india_office_location: Mapped[str | None] = mapped_column(String(140), nullable=True)
    stage: Mapped[CompanyStage] = mapped_column(
        Enum(CompanyStage, name="company_stage", native_enum=False),
        default=CompanyStage.unknown,
        nullable=False,
    )
    funding_usd_millions: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    employee_band: Mapped[str | None] = mapped_column(String(32), nullable=True)
    one_liner: Mapped[str | None] = mapped_column(String(300), nullable=True)
    relevance_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)

    filtered_out: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    filter_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)

    run: Mapped["PipelineRun"] = relationship(back_populates="companies")
    roles: Mapped[list["Role"]] = relationship(back_populates="company", cascade="all, delete-orphan")
