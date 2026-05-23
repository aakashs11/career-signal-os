import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, Float, ForeignKey, Integer, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.role import Role


class WlbSignal(enum.StrEnum):
    good = "good"
    mixed = "mixed"
    poor = "poor"
    unknown = "unknown"


class RoleSignal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "role_signals"

    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("roles.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    compensation_min_lpa: Mapped[float | None] = mapped_column(Numeric(8, 2), nullable=True)
    compensation_max_lpa: Mapped[float | None] = mapped_column(Numeric(8, 2), nullable=True)
    compensation_source: Mapped[str | None] = mapped_column(String(300), nullable=True)

    wlb_signal: Mapped[WlbSignal] = mapped_column(
        Enum(WlbSignal, name="wlb_signal", native_enum=False), default=WlbSignal.unknown, nullable=False
    )
    wlb_notes: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    ai_team_size_estimate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ai_team_context: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    recent_news: Mapped[str | None] = mapped_column(String(1500), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)

    role: Mapped["Role"] = relationship(back_populates="signal")
