import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict

from app.models.role import FitVerdict, WorkMode
from app.models.signal import WlbSignal


class RoleSignalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    compensation_min_lpa: float | None
    compensation_max_lpa: float | None
    compensation_source: str | None
    wlb_signal: WlbSignal
    wlb_notes: str | None
    ai_team_size_estimate: int | None
    ai_team_context: str | None
    recent_news: str | None
    confidence: float


class RoleScoreRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    weighted_score: float
    dimension_scores: dict[str, int]
    dimension_reasoning: dict[str, str]
    dealbreakers_triggered: list[str]
    confidence: float


class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    run_id: uuid.UUID
    company_id: uuid.UUID
    title: str
    location_city: str | None
    work_mode: WorkMode
    seniority_level: str | None
    jd_summary: str | None
    responsibilities: list[str]
    required_skills: list[str]
    nice_to_have_skills: list[str]
    source_url: str
    source_type: str
    posted_at: date | None
    age_days: int | None
    verdict: FitVerdict
    signal: RoleSignalRead | None
    score: RoleScoreRead | None


class RoleListResponse(BaseModel):
    items: list[RoleRead]
