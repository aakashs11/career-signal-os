import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.models.company_lead import CompanyLeadSourceType, CompanyLeadStatus


class CompanyLeadCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=180)
    signal_title: str = Field(min_length=1, max_length=240)
    signal_summary: str | None = None
    source_url: HttpUrl
    source_type: CompanyLeadSourceType
    confidence: float = Field(default=0.35, ge=0, le=1)
    career_page_url: HttpUrl | None = None
    notes: str | None = None


class CompanyLeadPatch(BaseModel):
    company_name: str | None = Field(default=None, min_length=1, max_length=180)
    signal_title: str | None = Field(default=None, min_length=1, max_length=240)
    signal_summary: str | None = None
    source_url: HttpUrl | None = None
    source_type: CompanyLeadSourceType | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    status: CompanyLeadStatus | None = None
    career_page_url: HttpUrl | None = None
    notes: str | None = None


class CompanyLeadPromote(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    job_url: HttpUrl
    location: str | None = None
    description: str | None = None


class CompanyLeadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_name: str
    signal_title: str
    signal_summary: str | None
    source_url: str
    source_type: CompanyLeadSourceType
    confidence: float
    status: CompanyLeadStatus
    career_page_url: str | None
    notes: str | None
    last_checked_at: datetime | None
    opportunity_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class CompanyLeadListResponse(BaseModel):
    items: list[CompanyLeadRead]


class CompanyLeadPromoteResult(BaseModel):
    lead: CompanyLeadRead
    opportunity_id: uuid.UUID
    created: bool
