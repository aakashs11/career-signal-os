import uuid

from pydantic import BaseModel, ConfigDict

from app.models.company import CompanyStage


class CompanyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    run_id: uuid.UUID
    name: str
    hq_location: str | None
    india_office_location: str | None
    stage: CompanyStage
    one_liner: str | None
    relevance_reason: str | None
    source_url: str
    filtered_out: bool
    filter_reason: str | None


class CompanyListResponse(BaseModel):
    items: list[CompanyRead]
