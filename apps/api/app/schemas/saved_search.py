import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.opportunity import OpportunityLiveSearchResult


class SavedSearchCreate(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    query: str = Field(min_length=1, max_length=240)
    location: str | None = None
    country: str | None = None
    remote: bool = False
    max_results: int = Field(default=20, ge=10, le=50)
    source_preference: str | None = None


class SavedSearchPatch(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=120)
    query: str | None = Field(default=None, min_length=1, max_length=240)
    location: str | None = None
    country: str | None = None
    remote: bool | None = None
    max_results: int | None = Field(default=None, ge=10, le=50)
    source_preference: str | None = None
    active: bool | None = None


class SavedSearchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    query: str
    location: str | None
    country: str | None
    remote: bool
    max_results: int
    source_preference: str | None
    active: bool
    last_run_at: datetime | None
    last_result_count: int
    last_run_status: str | None
    run_count: int
    created_at: datetime
    updated_at: datetime


class SavedSearchListResponse(BaseModel):
    items: list[SavedSearchRead]


class SavedSearchRunResult(BaseModel):
    saved_search: SavedSearchRead
    result: OpportunityLiveSearchResult
