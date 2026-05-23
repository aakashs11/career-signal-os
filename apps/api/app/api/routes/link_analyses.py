import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.session import SessionLocal, get_db_session
from app.models.link_analysis import CouncilRun, LinkAnalysis
from app.schemas.link_analysis import (
    CouncilRunRead,
    EvidenceItemRead,
    LinkAnalysisCreate,
    LinkAnalysisCreated,
    LinkAnalysisEvent,
    LinkAnalysisListItem,
    LinkAnalysisListResponse,
    LinkAnalysisRead,
    NormalizedJobPostingRead,
    PersonaRecommendationRead,
)
from app.services.link_analysis.pipeline import LinkAnalysisOrchestrator

router = APIRouter(prefix="/link-analyses", tags=["link-analyses"])
orchestrator = LinkAnalysisOrchestrator()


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


def _to_read_model(analysis: LinkAnalysis) -> LinkAnalysisRead:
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
        posting=(
            NormalizedJobPostingRead.model_validate(analysis.posting)
            if analysis.posting is not None
            else None
        ),
        source_evidence=[
            EvidenceItemRead.model_validate(item) for item in analysis.evidence_items
        ],
        council=(
            CouncilRunRead.model_validate(analysis.council_run)
            if analysis.council_run is not None
            else None
        ),
        adjacent_personas=[
            PersonaRecommendationRead.model_validate(item) for item in analysis.personas
        ],
    )


@router.post("", response_model=LinkAnalysisCreated, status_code=status.HTTP_201_CREATED)
def create_link_analysis(
    payload: LinkAnalysisCreate,
    background_tasks: BackgroundTasks,
    auto_start: bool = Query(default=True),
    db: Session = Depends(get_db_session),
) -> LinkAnalysisCreated:
    analysis = LinkAnalysis(
        source_url=str(payload.url),
        target_persona_override=payload.target_persona_override,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    if auto_start:
        background_tasks.add_task(orchestrator.execute, analysis.id)

    return LinkAnalysisCreated(analysis_id=analysis.id, status=analysis.status)


@router.get("", response_model=LinkAnalysisListResponse)
def list_link_analyses(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db_session),
) -> LinkAnalysisListResponse:
    items = db.scalars(_analysis_query().limit(limit)).all()
    return LinkAnalysisListResponse(
        items=[LinkAnalysisListItem.model_validate(item) for item in items]
    )


@router.get("/{analysis_id}", response_model=LinkAnalysisRead)
def get_link_analysis(
    analysis_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> LinkAnalysisRead:
    analysis = db.scalar(_analysis_query().where(LinkAnalysis.id == analysis_id))
    if analysis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    return _to_read_model(analysis)


@router.get("/{analysis_id}/events")
async def stream_link_analysis_events(analysis_id: uuid.UUID) -> StreamingResponse:
    async def event_stream() -> AsyncIterator[str]:
        last_payload = ""
        while True:
            with SessionLocal() as db:
                analysis = db.scalar(
                    select(LinkAnalysis).where(LinkAnalysis.id == analysis_id)
                )
                if analysis is None:
                    payload = json.dumps({"error": "Analysis not found"})
                    yield f"event: error\ndata: {payload}\n\n"
                    return

                event = LinkAnalysisEvent(
                    analysis_id=analysis.id,
                    status=analysis.status,
                    current_stage=analysis.current_stage,
                    progress_percent=analysis.progress_percent,
                    stage_notes=analysis.stage_notes,
                )
                payload = event.model_dump_json()
                if payload != last_payload:
                    yield f"event: update\ndata: {payload}\n\n"
                    last_payload = payload

                if analysis.status.value in {"completed", "failed"}:
                    return
            await asyncio.sleep(1)

    return StreamingResponse(event_stream(), media_type="text/event-stream")
