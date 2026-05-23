import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.db.session import SessionLocal, get_db_session
from app.models.company import Company
from app.models.link_analysis import (
    AnalysisEvidence,
    CouncilBallot,
    CouncilRun,
    LinkAnalysis,
    LinkAnalysisStatus,
    NormalizedJobPosting,
    PersonaRecommendation,
)
from app.models.opportunity import (
    ApplicationRecord,
    ApplicationStatus,
    Opportunity,
    OpportunityOriginType,
    OpportunitySource,
    OpportunitySourceKind,
    OpportunityWorkflowStatus,
    SourceValidationStatus,
)
from app.models.resume import ResumeDocument
from app.models.role import Role
from app.models.run import PipelineRun
from app.models.score import RoleScore
from app.models.signal import RoleSignal
from app.schemas.link_analysis import (
    CouncilRunRead,
    EvidenceItemRead,
    LinkAnalysisRead,
    NormalizedJobPostingRead,
    PersonaRecommendationRead,
)
from app.schemas.opportunity import (
    ApplicationRecordRead,
    AttachResumeRequest,
    BatchRoleAnalysisRead,
    LinkedResumeRead,
    OpportunityDetailRead,
    OpportunityEvent,
    OpportunityImportLink,
    OpportunityImportManual,
    OpportunityImportResult,
    OpportunityListItemRead,
    OpportunityListResponse,
    OpportunityLiveSaveRequest,
    OpportunityLiveSaveResult,
    OpportunityLiveSearchRequest,
    OpportunityLiveSearchResult,
    OpportunityPatch,
    OpportunityRead,
    OpportunityScanRequest,
    OpportunityScanResult,
    OpportunitySourceRead,
)
from app.services.job_sources import scan_configured_sources
from app.services.link_analysis.extraction import (
    EvidenceSnippet,
    ExtractedJobPosting,
    build_manual_job_posting,
    heuristic_risks_from_posting,
)
from app.services.link_analysis.pipeline import LinkAnalysisOrchestrator
from app.services.link_analysis.review import review_job
from app.services.link_analysis.source_validation import validate_public_job_url
from app.services.live_search import LiveSearchQuery, run_live_search
from app.services.opportunity_projection import (
    OpportunityFilters,
    OpportunityProjectionService,
    resolve_linked_resume,
    serialize_batch_role,
    serialize_opportunity_list_item,
)

router = APIRouter(prefix="/opportunities", tags=["opportunities"])
projection_service = OpportunityProjectionService()
link_orchestrator = LinkAnalysisOrchestrator()
settings = get_settings()


def _analysis_query() -> Any:
    return (
        select(LinkAnalysis)
        .options(
            selectinload(LinkAnalysis.posting),
            selectinload(LinkAnalysis.evidence_items),
            selectinload(LinkAnalysis.personas),
            selectinload(LinkAnalysis.council_run).selectinload(CouncilRun.ballots),
        )
        .order_by(LinkAnalysis.created_at.desc())
    )


def _to_link_analysis_read(analysis: LinkAnalysis) -> LinkAnalysisRead:
    return LinkAnalysisRead(
        id=analysis.id,
        source_url=analysis.source_url,
        normalized_url=analysis.normalized_url,
        status=analysis.status,
        current_stage=analysis.current_stage,
        progress_percent=analysis.progress_percent,
        stage_notes=analysis.stage_notes,
        vendor=analysis.vendor,
        fetch_strategy=analysis.fetch_strategy,
        target_persona_override=analysis.target_persona_override,
        verdict=analysis.verdict,
        score_band=analysis.score_band,
        confidence=analysis.confidence,
        disagreement_level=analysis.disagreement_level,
        recommended_next_action=analysis.recommended_next_action,
        why_fit_summary=analysis.why_fit_summary,
        why_not_summary=analysis.why_not_summary,
        top_strengths=analysis.top_strengths,
        blocking_risks=analysis.blocking_risks,
        key_questions=analysis.key_questions,
        recommended_steps=analysis.recommended_steps,
        created_at=analysis.created_at,
        updated_at=analysis.updated_at,
        posting=(NormalizedJobPostingRead.model_validate(analysis.posting) if analysis.posting else None),
        source_evidence=[EvidenceItemRead.model_validate(item) for item in analysis.evidence_items],
        council=(CouncilRunRead.model_validate(analysis.council_run) if analysis.council_run else None),
        adjacent_personas=[
            PersonaRecommendationRead.model_validate(item) for item in analysis.personas
        ],
    )


def _apply_review_to_analysis(
    analysis: LinkAnalysis,
    *,
    posting_data: ExtractedJobPosting,
    review_result: Any,
    heuristic_evidence: list[EvidenceSnippet],
) -> None:
    analysis.status = LinkAnalysisStatus.completed
    analysis.current_stage = "completed"
    analysis.progress_percent = 100.0
    analysis.stage_notes = "Analysis complete."
    analysis.vendor = posting_data.vendor
    analysis.fetch_strategy = posting_data.fetch_strategy
    analysis.normalized_url = posting_data.normalized_url or analysis.normalized_url
    analysis.verdict = review_result.verdict
    analysis.score_band = review_result.score_band
    analysis.confidence = review_result.confidence
    analysis.disagreement_level = review_result.disagreement_level
    analysis.recommended_next_action = review_result.recommended_next_action
    analysis.why_fit_summary = review_result.why_fit_summary
    analysis.why_not_summary = review_result.why_not_summary
    analysis.top_strengths = review_result.top_strengths
    analysis.blocking_risks = review_result.blocking_risks
    analysis.key_questions = review_result.key_questions
    analysis.recommended_steps = review_result.recommended_steps

    analysis.posting = NormalizedJobPosting(
        analysis_id=analysis.id,
        vendor=posting_data.vendor,
        title=posting_data.title,
        company=posting_data.company,
        location=posting_data.location,
        work_mode=posting_data.work_mode,
        employment_type=posting_data.employment_type,
        seniority=posting_data.seniority,
        compensation_text=posting_data.compensation_text,
        posted_at_raw=posting_data.posted_at_raw,
        jd_summary=posting_data.jd_summary,
        responsibilities=posting_data.responsibilities,
        required_skills=posting_data.required_skills,
        preferred_skills=posting_data.preferred_skills,
        raw_text=posting_data.raw_text,
        extraction_confidence=posting_data.extraction_confidence,
    )
    analysis.evidence_items = [
        AnalysisEvidence(
            analysis_id=analysis.id,
            kind=item.kind,
            label=item.label,
            snippet=item.snippet,
            source_locator=item.source_locator,
            confidence=item.confidence,
        )
        for item in [*posting_data.evidence, *heuristic_evidence]
    ]
    analysis.personas = [
        PersonaRecommendation(
            analysis_id=analysis.id,
            name=str(persona["name"]),
            why_this_persona=str(persona["why_this_persona"]),
            fit_delta_vs_primary=float(persona["fit_delta_vs_primary"]),
            required_signals=list(persona["required_signals"]),
            missing_signals=list(persona["missing_signals"]),
            resume_reframing=str(persona["resume_reframing"]),
            interview_angle=str(persona["interview_angle"]),
            confidence=float(persona["confidence"]),
        )
        for persona in review_result.personas
    ]
    if review_result.mode == "council" and review_result.disagreement_level is not None:
        analysis.council_run = CouncilRun(
            analysis_id=analysis.id,
            protocol="debate",
            models_used=review_result.models_used,
            chairman_model=review_result.models_used[0]["model"] if review_result.models_used else None,
            confidence=review_result.confidence,
            disagreement_level=review_result.disagreement_level,
            consensus_summary=review_result.consensus_summary,
            dissent_summary=review_result.dissent_summary,
            latency_ms=review_result.latency_ms,
            raw_result=review_result.raw_result,
            ballots=[
                CouncilBallot(
                    model_label=ballot.label,
                    provider=ballot.provider,
                    model=ballot.model,
                    stance=ballot.verdict,
                    fit_score=ballot.score,
                    confidence=ballot.confidence,
                    reasoning_summary=ballot.reasoning_summary,
                    payload=ballot.payload,
                )
                for ballot in review_result.ballots
            ],
        )


@router.get("", response_model=OpportunityListResponse)
def list_opportunities(
    q: str | None = Query(default=None),
    workflow_status: OpportunityWorkflowStatus | None = Query(default=None),
    source_kind: str | None = Query(default=None),
    fit_verdict: str | None = Query(default=None),
    recommended_action: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort: str = Query(default="updated"),
    db: Session = Depends(get_db_session),
) -> OpportunityListResponse:
    parsed_source_kind = (
        OpportunitySourceKind(source_kind) if source_kind is not None else None
    )
    filters = OpportunityFilters(
        q=q,
        workflow_status=workflow_status,
        source_kind=parsed_source_kind,
        fit_verdict=fit_verdict,
        recommended_action=recommended_action,
    )
    items, total = projection_service.list_opportunities(
        db,
        filters=filters,
        page=page,
        page_size=page_size,
        sort=sort,
    )
    return OpportunityListResponse(
        items=[OpportunityListItemRead.model_validate(serialize_opportunity_list_item(db, item)) for item in items],
        total=total,
    )


@router.post("/import-link", response_model=OpportunityImportResult, status_code=status.HTTP_201_CREATED)
def import_link(
    payload: OpportunityImportLink,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db_session),
) -> OpportunityImportResult:
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OPENAI_API_KEY is required before reviewing pasted job links.",
        )

    validation = validate_public_job_url(str(payload.url))
    if validation.source_validation_status.value != "validated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=validation.source_error or "The pasted job link could not be validated.",
        )

    opportunity = projection_service.create_placeholder_from_link(db, validation)
    analysis = LinkAnalysis(
        opportunity_id=opportunity.id,
        source_url=validation.resolved_url,
        target_persona_override=payload.target_persona_override,
    )
    db.add(analysis)
    db.commit()
    db.refresh(opportunity)
    db.refresh(analysis)
    background_tasks.add_task(link_orchestrator.execute, analysis.id)
    return OpportunityImportResult(
        opportunity_id=opportunity.id,
        analysis_id=analysis.id,
        status=analysis.status.value,
    )


@router.post("/import-manual", response_model=OpportunityImportResult, status_code=status.HTTP_201_CREATED)
def import_manual(
    payload: OpportunityImportManual,
    db: Session = Depends(get_db_session),
) -> OpportunityImportResult:
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OPENAI_API_KEY is required before reviewing pasted job descriptions.",
        )

    posting = build_manual_job_posting(
        title=payload.title,
        company=payload.company_name,
        job_description=payload.job_description,
        location=payload.location,
        work_mode=payload.work_mode,
        compensation_text=payload.compensation_text,
        source_url=str(payload.source_url) if payload.source_url else None,
    )
    heuristic_risks, heuristic_evidence = heuristic_risks_from_posting(posting)
    review = review_job(posting, heuristic_risks, payload.target_persona_override)

    source_url = str(payload.source_url) if payload.source_url else "manual://pasted-description"
    analysis = LinkAnalysis(
        source_url=source_url,
        normalized_url=str(payload.source_url) if payload.source_url else None,
        target_persona_override=payload.target_persona_override,
    )
    db.add(analysis)
    db.flush()
    _apply_review_to_analysis(
        analysis,
        posting_data=posting,
        review_result=review,
        heuristic_evidence=heuristic_evidence,
    )
    opportunity = projection_service.upsert_from_link_analysis(db, analysis)
    db.commit()
    db.refresh(opportunity)
    db.refresh(analysis)
    return OpportunityImportResult(
        opportunity_id=opportunity.id,
        analysis_id=analysis.id,
        status=analysis.status.value,
    )


@router.post("/scan", response_model=OpportunityScanResult)
def scan_opportunity_sources(
    payload: OpportunityScanRequest | None = None,
    db: Session = Depends(get_db_session),
) -> OpportunityScanResult:
    result = scan_configured_sources(
        db,
        config_path=payload.config_path if payload is not None else None,
    )
    db.commit()
    return OpportunityScanResult(
        scanned_sources=result.scanned_sources,
        fetched_jobs=result.fetched_jobs,
        matched_jobs=result.matched_jobs,
        created=result.created,
        updated=result.updated,
        skipped=result.skipped,
        errors=result.errors,
    )


@router.post("/live-search", response_model=OpportunityLiveSearchResult)
def live_search_opportunities(payload: OpportunityLiveSearchRequest) -> OpportunityLiveSearchResult:
    if not payload.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query is required for live search.",
        )
    result = run_live_search(
        LiveSearchQuery(
            query=payload.query,
            location=payload.location,
            country=payload.country,
            remote=payload.remote,
            max_results=payload.max_results,
        )
    )
    return OpportunityLiveSearchResult.model_validate(result)


@router.post("/live-search/save", response_model=OpportunityLiveSaveResult, status_code=status.HTTP_201_CREATED)
def save_live_search_result(
    payload: OpportunityLiveSaveRequest,
    db: Session = Depends(get_db_session),
) -> OpportunityLiveSaveResult:
    if not payload.url.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A valid source URL is required to save a live result.",
        )

    existing = db.scalar(select(Opportunity).where(Opportunity.normalized_url == payload.url))
    created = existing is None
    opportunity = existing or Opportunity(
        title=payload.title,
        company_name=payload.company,
        location=payload.location,
        work_mode=None,
        normalized_url=payload.url,
        source_display_url=payload.url,
        resolved_source_url=payload.url,
        source_vendor=payload.source or "live_search",
        source_validation_status=SourceValidationStatus.pending,
        source_kind=OpportunitySourceKind.market_scan,
        workflow_status=OpportunityWorkflowStatus.reviewing,
    )
    if created:
        db.add(opportunity)
        db.flush()

    opportunity.title = payload.title
    opportunity.company_name = payload.company
    opportunity.location = payload.location
    opportunity.normalized_url = payload.url
    opportunity.source_display_url = payload.url
    opportunity.resolved_source_url = payload.url
    opportunity.source_vendor = payload.source or "live_search"
    opportunity.source_validation_status = SourceValidationStatus.pending
    opportunity.source_kind = OpportunitySourceKind.market_scan
    opportunity.workflow_status = OpportunityWorkflowStatus.reviewing
    opportunity.why_fit_summary = (payload.description or "")[:900] or None

    if opportunity.application_record is None:
        opportunity.application_record = ApplicationRecord(
            opportunity_id=opportunity.id,
            status=ApplicationStatus.deciding,
            next_step="Open the source link, verify the JD, then decide whether to analyze fit.",
            contact_log=[],
        )

    existing_source = next(
        (
            source
            for source in opportunity.sources
            if source.origin_type == OpportunityOriginType.market_scan and source.source_url == payload.url
        ),
        None,
    )
    raw_metadata = {
        "live_search": True,
        "posted_at": payload.posted_at,
        "description_preview": (payload.description or "")[:1200],
    }
    if existing_source is None:
        opportunity.sources.append(
            OpportunitySource(
                opportunity_id=opportunity.id,
                origin_type=OpportunityOriginType.market_scan,
                source_url=payload.url,
                source_label=payload.source or "Live search",
                vendor=payload.source or "live_search",
                raw_metadata=raw_metadata,
            )
        )
    else:
        existing_source.source_label = payload.source or "Live search"
        existing_source.vendor = payload.source or "live_search"
        existing_source.raw_metadata = raw_metadata
        db.add(existing_source)

    db.commit()
    db.refresh(opportunity)
    return OpportunityLiveSaveResult(
        opportunity_id=opportunity.id,
        created=created,
        status=opportunity.workflow_status.value,
    )


@router.get("/{opportunity_id}", response_model=OpportunityDetailRead)
def get_opportunity(
    opportunity_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> OpportunityDetailRead:
    opportunity = projection_service.get_opportunity(db, opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")

    link_analysis = None
    batch_role = None
    if opportunity.latest_analysis_kind and opportunity.latest_analysis_ref_id:
        if opportunity.latest_analysis_kind.value == "link":
            analysis = db.scalar(_analysis_query().where(LinkAnalysis.id == opportunity.latest_analysis_ref_id))
            if analysis is not None:
                link_analysis = _to_link_analysis_read(analysis)
        if opportunity.latest_analysis_kind.value == "batch":
            row = db.execute(
                select(Role, Company, RoleSignal, RoleScore, PipelineRun)
                .join(Company, Company.id == Role.company_id)
                .join(RoleSignal, RoleSignal.role_id == Role.id)
                .join(RoleScore, RoleScore.role_id == Role.id)
                .join(PipelineRun, PipelineRun.id == Role.run_id)
                .where(Role.id == opportunity.latest_analysis_ref_id)
            ).one_or_none()
            if row is not None:
                role, company, signal, score, run = row
                batch_role = BatchRoleAnalysisRead.model_validate(
                    serialize_batch_role(role, company, signal, score, run)
                )

    linked_resume = resolve_linked_resume(db, opportunity)
    if opportunity.application_record is None:
        projection_service._ensure_application_record(opportunity)
        db.commit()
        db.refresh(opportunity)

    return OpportunityDetailRead(
        opportunity=OpportunityRead.model_validate(opportunity),
        sources=[OpportunitySourceRead.model_validate(item) for item in opportunity.sources],
        application_record=ApplicationRecordRead.model_validate(opportunity.application_record),
        linked_resume=(
            LinkedResumeRead(
                id=linked_resume.id,
                display_name=linked_resume.display_name,
                canonical_path=linked_resume.canonical_path,
                latest_pdf_path=linked_resume.latest_pdf_path,
                template_style=linked_resume.template_style,
            )
            if linked_resume is not None
            else None
        ),
        link_analysis=link_analysis,
        batch_role=batch_role,
    )


@router.patch("/{opportunity_id}", response_model=OpportunityDetailRead)
def patch_opportunity(
    opportunity_id: uuid.UUID,
    payload: OpportunityPatch,
    db: Session = Depends(get_db_session),
) -> OpportunityDetailRead:
    opportunity = projection_service.get_opportunity(db, opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    if payload.archived:
        opportunity.workflow_status = OpportunityWorkflowStatus.archived
    elif payload.workflow_status is not None:
        opportunity.workflow_status = payload.workflow_status
    if payload.primary_resume_id is not None:
        opportunity.primary_resume_id = payload.primary_resume_id
    if opportunity.application_record is None:
        projection_service._ensure_application_record(opportunity)
    if payload.application_status is not None and opportunity.application_record is not None:
        opportunity.application_record.status = payload.application_status
        if payload.application_status == ApplicationStatus.applied and opportunity.application_record.applied_at is None:
            opportunity.application_record.applied_at = datetime.now(UTC)
    if payload.notes is not None and opportunity.application_record is not None:
        opportunity.application_record.notes = payload.notes
    if payload.next_step is not None and opportunity.application_record is not None:
        opportunity.application_record.next_step = payload.next_step
    if payload.archived and opportunity.application_record is not None:
        opportunity.application_record.status = ApplicationStatus.archived
    db.add(opportunity)
    db.commit()
    return get_opportunity(opportunity_id, db)


@router.post("/{opportunity_id}/attach-resume", response_model=OpportunityDetailRead)
def attach_resume(
    opportunity_id: uuid.UUID,
    payload: AttachResumeRequest,
    db: Session = Depends(get_db_session),
) -> OpportunityDetailRead:
    opportunity = projection_service.get_opportunity(db, opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    resume = db.scalar(select(ResumeDocument).where(ResumeDocument.id == payload.resume_id))
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    opportunity.primary_resume_id = resume.id
    resume.linked_opportunity_id = opportunity.id
    db.add(opportunity)
    db.add(resume)
    db.commit()
    return get_opportunity(opportunity_id, db)


@router.get("/{opportunity_id}/events")
async def opportunity_events(opportunity_id: uuid.UUID) -> StreamingResponse:
    async def event_stream() -> AsyncIterator[str]:
        last_payload = ""
        while True:
            with SessionLocal() as db:
                opportunity = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id))
                if opportunity is None:
                    payload = json.dumps({"error": "Opportunity not found"})
                    yield f"event: error\ndata: {payload}\n\n"
                    return

                analysis = db.scalar(
                    select(LinkAnalysis)
                    .where(LinkAnalysis.opportunity_id == opportunity_id)
                    .order_by(LinkAnalysis.updated_at.desc())
                )
                if analysis is None:
                    event = OpportunityEvent(
                        opportunity_id=opportunity.id,
                        status="completed",
                        current_stage="completed",
                        progress_percent=100.0,
                        stage_notes="No active analysis.",
                        analysis_id=None,
                    )
                    yield f"event: update\ndata: {event.model_dump_json()}\n\n"
                    return

                event = OpportunityEvent(
                    opportunity_id=opportunity.id,
                    status=analysis.status.value,
                    current_stage=analysis.current_stage,
                    progress_percent=analysis.progress_percent,
                    stage_notes=analysis.stage_notes,
                    analysis_id=analysis.id,
                )
                payload = event.model_dump_json()
                if payload != last_payload:
                    yield f"event: update\ndata: {payload}\n\n"
                    last_payload = payload
                if analysis.status.value in {"completed", "failed"}:
                    return
            await asyncio.sleep(1)

    return StreamingResponse(event_stream(), media_type="text/event-stream")
