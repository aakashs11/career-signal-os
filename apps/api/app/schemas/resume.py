import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ResumeDocumentIndexRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str
    canonical_path: str
    linked_opportunity_id: uuid.UUID | None
    template_style: str
    latest_pdf_path: str | None
    file_hash: str
    is_archived: bool
    updated_at: datetime


class ResumeDocumentRead(ResumeDocumentIndexRead):
    content: dict[str, Any]


class ResumeDocumentUpdate(BaseModel):
    display_name: str | None = None
    template_style: str | None = None
    linked_opportunity_id: uuid.UUID | None = None
    content: dict[str, Any]


class ResumeDuplicateRequest(BaseModel):
    source_resume_id: uuid.UUID
    display_name: str
    linked_opportunity_id: uuid.UUID | None = None


class ResumeGenerateResult(BaseModel):
    resume_id: uuid.UUID
    generated: bool
    latest_pdf_path: str | None
    pdf_url: str | None
    tex_source: str
    log_excerpt: str
