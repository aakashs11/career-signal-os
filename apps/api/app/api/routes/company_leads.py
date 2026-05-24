import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.models.company_lead import CompanyLead, CompanyLeadStatus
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
from app.schemas.company_lead import (
    CompanyLeadCreate,
    CompanyLeadListResponse,
    CompanyLeadPatch,
    CompanyLeadPromote,
    CompanyLeadPromoteResult,
    CompanyLeadRead,
)

router = APIRouter(prefix="/company-leads", tags=["company-leads"])
DbSession = Annotated[Session, Depends(get_db_session)]


def _get_lead(db: Session, lead_id: uuid.UUID) -> CompanyLead:
    lead = db.get(CompanyLead, lead_id)
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company lead not found.")
    return lead


@router.get("", response_model=CompanyLeadListResponse)
def list_company_leads(
    db: DbSession,
    include_archived: bool = Query(default=False),
) -> CompanyLeadListResponse:
    statement = select(CompanyLead)
    if not include_archived:
        statement = statement.where(CompanyLead.status != CompanyLeadStatus.archived)
    statement = statement.order_by(CompanyLead.updated_at.desc(), CompanyLead.created_at.desc())
    leads = db.scalars(statement).all()
    return CompanyLeadListResponse(items=[CompanyLeadRead.model_validate(item) for item in leads])


@router.post("", response_model=CompanyLeadRead, status_code=status.HTTP_201_CREATED)
def create_company_lead(payload: CompanyLeadCreate, db: DbSession) -> CompanyLeadRead:
    lead = CompanyLead(
        company_name=payload.company_name.strip(),
        signal_title=payload.signal_title.strip(),
        signal_summary=(payload.signal_summary or "").strip() or None,
        source_url=str(payload.source_url),
        source_type=payload.source_type,
        confidence=payload.confidence,
        career_page_url=str(payload.career_page_url) if payload.career_page_url else None,
        notes=(payload.notes or "").strip() or None,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return CompanyLeadRead.model_validate(lead)


@router.patch("/{lead_id}", response_model=CompanyLeadRead)
def update_company_lead(lead_id: uuid.UUID, payload: CompanyLeadPatch, db: DbSession) -> CompanyLeadRead:
    lead = _get_lead(db, lead_id)
    update_data = payload.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        if key in {"source_url", "career_page_url"} and value is not None:
            value = str(value)
        if key in {"company_name", "signal_title", "signal_summary", "notes"} and value is not None:
            value = str(value).strip() or None
        setattr(lead, key, value)

    if not lead.company_name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Company name is required.")
    if not lead.signal_title:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Signal title is required.")

    lead.last_checked_at = datetime.now(UTC)
    db.commit()
    db.refresh(lead)
    return CompanyLeadRead.model_validate(lead)


@router.post("/{lead_id}/promote", response_model=CompanyLeadPromoteResult, status_code=status.HTTP_201_CREATED)
def promote_company_lead(
    lead_id: uuid.UUID,
    payload: CompanyLeadPromote,
    db: DbSession,
) -> CompanyLeadPromoteResult:
    lead = _get_lead(db, lead_id)
    job_url = str(payload.job_url)
    existing = db.scalar(select(Opportunity).where(Opportunity.normalized_url == job_url))
    created = existing is None
    opportunity = existing or Opportunity(
        title=payload.title.strip(),
        company_name=lead.company_name,
        location=(payload.location or "").strip() or None,
        work_mode=None,
        normalized_url=job_url,
        source_display_url=job_url,
        resolved_source_url=job_url,
        source_vendor="company_lead",
        source_validation_status=SourceValidationStatus.pending,
        source_kind=OpportunitySourceKind.market_scan,
        workflow_status=OpportunityWorkflowStatus.reviewing,
    )
    if created:
        db.add(opportunity)
        db.flush()

    opportunity.title = payload.title.strip()
    opportunity.company_name = lead.company_name
    opportunity.location = (payload.location or "").strip() or None
    opportunity.normalized_url = job_url
    opportunity.source_display_url = job_url
    opportunity.resolved_source_url = job_url
    opportunity.source_vendor = "company_lead"
    opportunity.source_validation_status = SourceValidationStatus.pending
    opportunity.source_kind = OpportunitySourceKind.market_scan
    opportunity.workflow_status = OpportunityWorkflowStatus.reviewing
    opportunity.why_fit_summary = (payload.description or lead.signal_summary or "")[:900] or None

    if opportunity.application_record is None:
        opportunity.application_record = ApplicationRecord(
            opportunity_id=opportunity.id,
            status=ApplicationStatus.deciding,
            next_step="Verify this role from the company-lead signal, then run fit analysis.",
            contact_log=[],
        )

    opportunity.sources.append(
        OpportunitySource(
            opportunity_id=opportunity.id,
            origin_type=OpportunityOriginType.market_scan,
            source_url=lead.source_url,
            source_label=f"Company lead: {lead.signal_title}",
            vendor=lead.source_type.value,
            raw_metadata={
                "company_lead_id": str(lead.id),
                "signal_summary": lead.signal_summary,
                "confidence": lead.confidence,
                "career_page_url": lead.career_page_url,
                "promoted_job_url": job_url,
            },
        )
    )

    lead.status = CompanyLeadStatus.promoted
    lead.opportunity_id = opportunity.id
    lead.last_checked_at = datetime.now(UTC)
    db.commit()
    db.refresh(lead)

    return CompanyLeadPromoteResult(
        lead=CompanyLeadRead.model_validate(lead),
        opportunity_id=opportunity.id,
        created=created,
    )
