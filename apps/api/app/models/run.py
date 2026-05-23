import enum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.role import Role


class RunStatus(enum.StrEnum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class PipelineRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "pipeline_runs"

    label: Mapped[str] = mapped_column(String(140), nullable=False)
    status: Mapped[RunStatus] = mapped_column(
        Enum(RunStatus, name="run_status", native_enum=False), default=RunStatus.pending, nullable=False
    )
    current_stage: Mapped[str] = mapped_column(String(32), default="stage_1", nullable=False)
    progress_percent: Mapped[float] = mapped_column(default=0.0, nullable=False)
    hard_constraints: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    rubric_weights: Mapped[dict[str, int]] = mapped_column(JSON, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)

    companies: Mapped[list["Company"]] = relationship(back_populates="run", cascade="all, delete-orphan")
    roles: Mapped[list["Role"]] = relationship(back_populates="run", cascade="all, delete-orphan")
