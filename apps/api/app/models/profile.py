import uuid

from sqlalchemy import ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class CandidateProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "candidate_profiles"

    name: Mapped[str] = mapped_column(String(140), nullable=False)
    headline: Mapped[str] = mapped_column(String(240), nullable=False)
    current_role: Mapped[str] = mapped_column(String(180), nullable=False)
    strengths: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    priorities: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    dealbreakers: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_locations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    default_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("resume_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
