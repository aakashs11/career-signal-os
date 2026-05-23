import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, HttpUrl

from app.models.link_analysis import (
    DisagreementLevel,
    FetchStrategy,
    LinkAnalysisStatus,
    LinkVerdict,
    RecommendedAction,
)


class LinkAnalysisCreate(BaseModel):
    url: HttpUrl
    target_persona_override: str | None = None


class EvidenceItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    label: str
    snippet: str
    source_locator: str | None
    confidence: float


class PersonaRecommendationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    why_this_persona: str
    fit_delta_vs_primary: float
    required_signals: list[str]
    missing_signals: list[str]
    resume_reframing: str
    interview_angle: str
    confidence: float


class CouncilBallotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    model_label: str
    provider: str
    model: str
    stance: str | None
    fit_score: float | None
    confidence: float | None
    reasoning_summary: str | None
    payload: dict[str, object]


class CouncilRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    protocol: str
    models_used: list[dict[str, str]]
    chairman_model: str | None
    confidence: float
    disagreement_level: DisagreementLevel
    consensus_summary: str | None
    dissent_summary: str | None
    latency_ms: int | None
    ballots: list[CouncilBallotRead]


class NormalizedJobPostingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    vendor: str | None
    title: str
    company: str
    location: str | None
    work_mode: str | None
    employment_type: str | None
    seniority: str | None
    compensation_text: str | None
    posted_at_raw: str | None
    jd_summary: str | None
    responsibilities: list[str]
    required_skills: list[str]
    preferred_skills: list[str]
    raw_text: str
    extraction_confidence: float


class LinkAnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_url: str
    normalized_url: str | None
    status: LinkAnalysisStatus
    current_stage: str
    progress_percent: float
    stage_notes: str | None
    vendor: str | None
    fetch_strategy: FetchStrategy | None
    target_persona_override: str | None
    verdict: LinkVerdict | None
    score_band: str | None
    confidence: float | None
    disagreement_level: DisagreementLevel | None
    recommended_next_action: RecommendedAction | None
    why_fit_summary: str | None
    why_not_summary: str | None
    top_strengths: list[str]
    blocking_risks: list[str]
    key_questions: list[str]
    recommended_steps: list[str]
    created_at: datetime
    updated_at: datetime
    posting: NormalizedJobPostingRead | None
    source_evidence: list[EvidenceItemRead]
    council: CouncilRunRead | None
    adjacent_personas: list[PersonaRecommendationRead]


class LinkAnalysisListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_url: str
    status: LinkAnalysisStatus
    current_stage: str
    progress_percent: float
    vendor: str | None
    verdict: LinkVerdict | None
    score_band: str | None
    created_at: datetime
    updated_at: datetime


class LinkAnalysisListResponse(BaseModel):
    items: list[LinkAnalysisListItem]


class LinkAnalysisCreated(BaseModel):
    analysis_id: uuid.UUID
    status: LinkAnalysisStatus


class LinkAnalysisEvent(BaseModel):
    analysis_id: uuid.UUID
    status: LinkAnalysisStatus
    current_stage: str
    progress_percent: float
    stage_notes: str | None
