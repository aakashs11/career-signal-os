import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    pass


class ResumeDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resume_documents"

    display_name: Mapped[str] = mapped_column(String(180), nullable=False)
    canonical_path: Mapped[str] = mapped_column(String(1000), nullable=False, unique=True)
    parent_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("resume_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    linked_opportunity_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("opportunities.id", ondelete="SET NULL"),
        nullable=True,
    )
    template_style: Mapped[str] = mapped_column(String(64), default="professional", nullable=False)
    latest_pdf_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    file_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
