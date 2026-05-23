import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.run import RunStatus

DEFAULT_WEIGHTS = {
    "product_ownership": 15,
    "shipping_speed": 12,
    "llm_rag_depth": 12,
    "compensation": 12,
    "ist_daytime": 10,
    "workload_boundaries": 10,
    "growth_non_monotony": 8,
    "company_stage": 7,
    "location": 7,
    "mission_alignment": 4,
    "side_project_compatibility": 3,
}


class HardConstraints(BaseModel):
    locations: list[str] = Field(default_factory=lambda: ["Bangalore", "Mumbai"])
    min_comp_lpa: int = 50
    acceptable_comp_floor_lpa: int = 40
    allow_client_facing: bool = False
    allow_night_overlap: bool = False


class RunCreate(BaseModel):
    label: str = Field(min_length=3, max_length=140)
    hard_constraints: HardConstraints = Field(default_factory=HardConstraints)
    rubric_weights: dict[str, int] = Field(default_factory=lambda: DEFAULT_WEIGHTS.copy())


class RunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    status: RunStatus
    current_stage: str
    progress_percent: float
    notes: str | None
    created_at: datetime
    updated_at: datetime


class RunListResponse(BaseModel):
    items: list[RunRead]
