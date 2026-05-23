import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Float, ForeignKey, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.role import Role


class RoleScore(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "role_scores"

    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("roles.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    weighted_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    dimension_scores: Mapped[dict[str, int]] = mapped_column(JSON, default=dict, nullable=False)
    dimension_reasoning: Mapped[dict[str, str]] = mapped_column(JSON, default=dict, nullable=False)
    dealbreakers_triggered: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)

    role: Mapped["Role"] = relationship(back_populates="score")
