import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.models.link_analysis import DisagreementLevel, RecommendedAction
from app.models.opportunity import (
    ApplicationStatus,
    OpportunityAnalysisKind,
    OpportunityOriginType,
    OpportunitySourceKind,
    OpportunityWorkflowStatus,
    SourceValidationStatus,
)
from app.schemas.link_analysis import LinkAnalysisRead


class OpportunityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    company_name: str
    location: str | None
    work_mode: str | None
    normalized_url: str | None
    source_display_url: str
    resolved_source_url: str | None
    source_vendor: str | None
    source_validation_status: SourceValidationStatus
    source_http_status: int | None
    source_checked_at: datetime | None
    source_error: str | None
    source_kind: OpportunitySourceKind
    workflow_status: OpportunityWorkflowStatus
    fit_verdict: str | None
    score_band: str | None
    confidence: float | None
    disagreement_level: DisagreementLevel | None
    recommended_action: RecommendedAction | None
    why_fit_summary: str | None
    why_not_summary: str | None
    primary_resume_id: uuid.UUID | None
    latest_analysis_kind: OpportunityAnalysisKind | None
    latest_analysis_ref_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class OpportunityListItemRead(OpportunityRead):
    application_status: ApplicationStatus | None
    next_step: str | None
    applied_at: datetime | None
    linked_resume_name: str | None
    queue_stage: str
    analysis_status: str | None
    scan_score: float | None = None
    role_family: str | None = None
    role_family_label: str | None = None
    industry_tags: list[str] = Field(default_factory=list)


class OpportunitySourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    origin_type: OpportunityOriginType
    source_url: str
    source_label: str | None
    vendor: str | None
    run_id: uuid.UUID | None
    role_id: uuid.UUID | None
    link_analysis_id: uuid.UUID | None
    captured_at: datetime
    raw_metadata: dict[str, object]


class ApplicationRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: ApplicationStatus
    notes: str | None
    next_step: str | None
    applied_at: datetime | None
    last_contact_at: datetime | None
    contact_log: list[dict[str, object]]


class LinkedResumeRead(BaseModel):
    id: uuid.UUID
    display_name: str
    canonical_path: str
    latest_pdf_path: str | None
    template_style: str


class BatchRoleAnalysisRead(BaseModel):
    role_id: uuid.UUID
    run_id: uuid.UUID
    run_label: str
    company_name: str
    title: str
    source_url: str
    source_type: str
    location_city: str | None
    work_mode: str
    seniority_level: str | None
    jd_summary: str | None
    responsibilities: list[str]
    required_skills: list[str]
    nice_to_have_skills: list[str]
    verdict: str
    weighted_score: float | None
    dimension_scores: dict[str, int]
    dimension_reasoning: dict[str, str]
    dealbreakers_triggered: list[str]
    score_confidence: float | None
    compensation_min_lpa: float | None
    compensation_max_lpa: float | None
    compensation_source: str | None
    wlb_signal: str | None
    wlb_notes: str | None
    ai_team_size_estimate: int | None
    ai_team_context: str | None
    recent_news: str | None
    updated_at: datetime


class OpportunityDetailRead(BaseModel):
    opportunity: OpportunityRead
    sources: list[OpportunitySourceRead]
    application_record: ApplicationRecordRead
    linked_resume: LinkedResumeRead | None
    link_analysis: LinkAnalysisRead | None
    batch_role: BatchRoleAnalysisRead | None


class OpportunityListResponse(BaseModel):
    items: list[OpportunityListItemRead]
    total: int


class LibrarySummaryRead(BaseModel):
    total_opportunities: int
    needs_review: int
    ready_to_apply: int
    resume_in_progress: int
    applied: int


class OpportunityImportLink(BaseModel):
    url: HttpUrl
    target_persona_override: str | None = None


class OpportunityImportManual(BaseModel):
    title: str
    company_name: str
    job_description: str
    location: str | None = None
    work_mode: str | None = None
    compensation_text: str | None = None
    source_url: HttpUrl | None = None
    target_persona_override: str | None = None


class OpportunityImportResult(BaseModel):
    opportunity_id: uuid.UUID
    analysis_id: uuid.UUID
    status: str


class OpportunityScanRequest(BaseModel):
    config_path: str | None = None


class OpportunityScanResult(BaseModel):
    scanned_sources: int
    fetched_jobs: int
    matched_jobs: int
    created: int
    updated: int
    skipped: int
    errors: list[str]


class OpportunityLiveSearchRequest(BaseModel):
    query: str
    location: str | None = None
    country: str | None = None
    remote: bool = False
    max_results: int = Field(default=20, ge=10, le=50)


class LiveJobResult(BaseModel):
    title: str
    company: str
    location: str
    source: str
    url: str
    posted_at: str
    description: str


class LiveSourceStatus(BaseModel):
    source: str
    status: str
    message: str


class OfficialPortalResult(BaseModel):
    country: str
    source: str
    url: str
    coverage: str
    search_url: str
    suggested_query: str


class RedditSignalResult(BaseModel):
    title: str
    subreddit: str
    url: str
    score: int
    comments: int
    created_utc: int
    snippet: str


class NewsSignalLink(BaseModel):
    source: str
    url: str
    coverage: str


class SourceDiscoveryLink(BaseModel):
    source: str
    url: str
    coverage: str


class OpportunityLiveSearchResult(BaseModel):
    searched_at: str
    job_results: list[LiveJobResult]
    source_status: list[LiveSourceStatus]
    official_portals: list[OfficialPortalResult]
    reddit_signals: list[RedditSignalResult]
    news_signals: list[NewsSignalLink]
    source_links: list[SourceDiscoveryLink]


class OpportunityLiveSaveRequest(BaseModel):
    title: str
    company: str
    location: str | None = None
    source: str | None = None
    url: str
    posted_at: str | None = None
    description: str | None = None


class OpportunityLiveSaveResult(BaseModel):
    opportunity_id: uuid.UUID
    created: bool
    status: str


class OpportunityPatch(BaseModel):
    workflow_status: OpportunityWorkflowStatus | None = None
    primary_resume_id: uuid.UUID | None = None
    application_status: ApplicationStatus | None = None
    notes: str | None = None
    next_step: str | None = None
    archived: bool | None = None


class AttachResumeRequest(BaseModel):
    resume_id: uuid.UUID


class OpportunityEvent(BaseModel):
    opportunity_id: uuid.UUID
    status: str
    current_stage: str
    progress_percent: float
    stage_notes: str | None
    analysis_id: uuid.UUID | None = None
