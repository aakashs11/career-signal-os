from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TypedDict
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.company import Company
from app.models.link_analysis import LinkAnalysis, RecommendedAction
from app.models.opportunity import (
    ApplicationRecord,
    ApplicationStatus,
    Opportunity,
    OpportunityAnalysisKind,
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
from app.services.link_analysis.source_validation import SourceValidationResult


@dataclass(frozen=True)
class OpportunityFilters:
    q: str | None = None
    workflow_status: OpportunityWorkflowStatus | None = None
    source_kind: OpportunitySourceKind | None = None
    fit_verdict: str | None = None
    recommended_action: str | None = None


class SerializedBatchRole(TypedDict):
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


class OpportunityProjectionService:
    def create_placeholder_from_link(self, db: Session, validation: SourceValidationResult) -> Opportunity:
        company = _domain_company_fallback(validation.resolved_url)
        opportunity = db.scalar(
            select(Opportunity).where(
                Opportunity.normalized_url == validation.resolved_url,
                Opportunity.source_kind == OpportunitySourceKind.manual_link,
            )
        )

        if opportunity is None:
            opportunity = Opportunity(
                title="Analyzing role",
                company_name=company,
                location=None,
                work_mode=None,
                normalized_url=validation.resolved_url,
                source_display_url=validation.resolved_url,
                resolved_source_url=validation.resolved_url,
                source_vendor=validation.source_vendor,
                source_validation_status=validation.source_validation_status,
                source_http_status=validation.source_http_status,
                source_checked_at=datetime.now(UTC),
                source_error=validation.source_error,
                source_kind=OpportunitySourceKind.manual_link,
                workflow_status=OpportunityWorkflowStatus.reviewing,
            )
            db.add(opportunity)
            db.flush()
        else:
            opportunity.normalized_url = validation.resolved_url
            opportunity.source_display_url = validation.resolved_url
            opportunity.resolved_source_url = validation.resolved_url
            opportunity.source_vendor = validation.source_vendor
            opportunity.source_validation_status = validation.source_validation_status
            opportunity.source_http_status = validation.source_http_status
            opportunity.source_checked_at = datetime.now(UTC)
            opportunity.source_error = validation.source_error
            opportunity.source_kind = OpportunitySourceKind.manual_link
            opportunity.workflow_status = OpportunityWorkflowStatus.reviewing

        self._ensure_application_record(opportunity)
        db.flush()
        return opportunity

    def upsert_from_link_analysis(self, db: Session, analysis: LinkAnalysis) -> Opportunity:
        posting = analysis.posting
        opportunity = None
        is_manual_input = (analysis.vendor or "").lower() == "manual" or analysis.source_url.startswith("manual://")
        if analysis.opportunity_id is not None:
            opportunity = db.scalar(select(Opportunity).where(Opportunity.id == analysis.opportunity_id))

        title = posting.title if posting is not None else "Analyzing role"
        company_name = posting.company if posting is not None else _domain_company_fallback(analysis.source_url)
        location = posting.location if posting is not None else None
        work_mode = posting.work_mode if posting is not None else None
        normalized_url = analysis.normalized_url or (None if is_manual_input else analysis.source_url)
        source_display_url = analysis.source_url if not analysis.source_url.startswith("manual://") else "Pasted description"
        resolved_source_url = None if is_manual_input else normalized_url
        source_validation_status = (
            SourceValidationStatus.pending
            if is_manual_input and normalized_url
            else SourceValidationStatus.validated
        )

        if opportunity is None:
            opportunity = self._find_existing_opportunity(
                db,
                normalized_url=normalized_url,
                title=title,
                company_name=company_name,
                location=location,
            )

        if opportunity is None:
            opportunity = Opportunity(
                title=title,
                company_name=company_name,
                location=location,
                work_mode=work_mode,
                normalized_url=normalized_url,
                source_display_url=source_display_url,
                source_vendor=analysis.vendor,
                source_kind=OpportunitySourceKind.manual_link,
            )
            db.add(opportunity)
            db.flush()

        opportunity.title = title
        opportunity.company_name = company_name
        opportunity.location = location
        opportunity.work_mode = work_mode
        opportunity.normalized_url = normalized_url
        opportunity.source_display_url = source_display_url
        opportunity.resolved_source_url = resolved_source_url
        opportunity.source_vendor = analysis.vendor
        opportunity.source_validation_status = source_validation_status
        opportunity.source_http_status = 200 if not is_manual_input else None
        opportunity.source_checked_at = datetime.now(UTC)
        opportunity.source_error = (
            "Source link stored but not checked." if is_manual_input and normalized_url else None
        )
        opportunity.source_kind = OpportunitySourceKind.manual_link
        opportunity.fit_verdict = analysis.verdict.value if analysis.verdict is not None else None
        opportunity.score_band = analysis.score_band
        opportunity.confidence = analysis.confidence
        opportunity.disagreement_level = analysis.disagreement_level
        opportunity.recommended_action = analysis.recommended_next_action
        opportunity.why_fit_summary = analysis.why_fit_summary
        opportunity.why_not_summary = analysis.why_not_summary
        opportunity.latest_analysis_kind = OpportunityAnalysisKind.link
        opportunity.latest_analysis_ref_id = analysis.id
        opportunity.workflow_status = _workflow_from_link_action(analysis.recommended_next_action)

        analysis.opportunity_id = opportunity.id
        self._ensure_application_record(opportunity)
        if opportunity.application_record is not None:
            opportunity.application_record.status = _application_status_from_link_action(
                analysis.recommended_next_action
            )
            opportunity.application_record.next_step = (
                analysis.recommended_steps[0] if analysis.recommended_steps else opportunity.application_record.next_step
            )

        self._upsert_source(
            db,
            opportunity=opportunity,
            origin_type=OpportunityOriginType.link_analysis,
            source_url=analysis.source_url,
            source_label=(
                "Pasted description" if is_manual_input else (analysis.vendor or "Pasted link").replace("_", " ").title()
            ),
            vendor=analysis.vendor,
            link_analysis_id=analysis.id,
            raw_metadata={
                "normalized_url": normalized_url,
                "status": analysis.status.value,
                "input_mode": "manual" if is_manual_input else "url",
            },
        )
        db.flush()
        return opportunity

    def sync_run_opportunities(self, db: Session, run: PipelineRun) -> int:
        rows = db.execute(
            select(Role, Company, RoleSignal, RoleScore)
            .join(Company, Company.id == Role.company_id)
            .join(RoleSignal, RoleSignal.role_id == Role.id)
            .join(RoleScore, RoleScore.role_id == Role.id)
            .where(Role.run_id == run.id)
            .order_by(RoleScore.weighted_score.desc())
        ).all()
        synced = 0
        for role, company, signal, score in rows:
            self.upsert_from_batch_role(
                db,
                role=role,
                company=company,
                signal=signal,
                score=score,
                run=run,
            )
            synced += 1
        db.flush()
        return synced

    def upsert_from_batch_role(
        self,
        db: Session,
        *,
        role: Role,
        company: Company,
        signal: RoleSignal,
        score: RoleScore,
        run: PipelineRun,
    ) -> Opportunity:
        opportunity = self._find_existing_opportunity(
            db,
            normalized_url=role.source_url,
            title=role.title,
            company_name=company.name,
            location=role.location_city,
        )
        if opportunity is None:
            opportunity = Opportunity(
                title=role.title,
                company_name=company.name,
                location=role.location_city,
                work_mode=role.work_mode.value,
                normalized_url=role.source_url,
                source_display_url=role.source_url,
                resolved_source_url=role.source_url,
                source_vendor=role.source_type,
                source_validation_status=SourceValidationStatus.synthetic,
                source_kind=OpportunitySourceKind.market_scan,
            )
            db.add(opportunity)
            db.flush()

        opportunity.title = role.title
        opportunity.company_name = company.name
        opportunity.location = role.location_city
        opportunity.work_mode = role.work_mode.value
        opportunity.normalized_url = role.source_url
        opportunity.source_display_url = role.source_url
        opportunity.resolved_source_url = role.source_url
        opportunity.source_vendor = role.source_type
        opportunity.source_validation_status = SourceValidationStatus.synthetic
        opportunity.source_error = "Synthetic scan link. Verify manually before trusting."
        opportunity.source_kind = OpportunitySourceKind.market_scan
        opportunity.fit_verdict = role.verdict.value
        opportunity.score_band = _batch_score_band(score.weighted_score)
        opportunity.confidence = score.confidence
        opportunity.disagreement_level = None
        opportunity.recommended_action = _recommended_action_from_role(role.verdict.value, score.weighted_score)
        opportunity.why_fit_summary = _positive_summary(score)
        opportunity.why_not_summary = _risk_summary(signal, score)
        opportunity.latest_analysis_kind = OpportunityAnalysisKind.batch
        opportunity.latest_analysis_ref_id = role.id
        opportunity.workflow_status = _workflow_from_role(role.verdict.value)

        self._ensure_application_record(opportunity)
        if opportunity.application_record is not None:
            opportunity.application_record.status = _application_status_from_role(role.verdict.value)
            opportunity.application_record.next_step = _default_next_step_from_role(role.verdict.value)

        self._upsert_source(
            db,
            opportunity=opportunity,
            origin_type=OpportunityOriginType.batch_role,
            source_url=role.source_url,
            source_label=run.label,
            vendor=role.source_type,
            run_id=run.id,
            role_id=role.id,
            raw_metadata={
                "company_stage": company.stage.value,
                "weighted_score": score.weighted_score,
            },
        )
        db.flush()
        return opportunity

    def get_library_summary(self, db: Session) -> dict[str, int]:
        opportunities = db.scalars(select(Opportunity)).all()
        return {
            "total_opportunities": len(opportunities),
            "needs_review": sum(
                1
                for item in opportunities
                if item.recommended_action is not None and item.recommended_action.value == "needs_review"
            ),
            "ready_to_apply": sum(
                1 for item in opportunities if item.workflow_status == OpportunityWorkflowStatus.ready_to_apply
            ),
            "resume_in_progress": sum(
                1 for item in opportunities if item.workflow_status == OpportunityWorkflowStatus.resume_in_progress
            ),
            "applied": sum(1 for item in opportunities if item.workflow_status == OpportunityWorkflowStatus.applied),
        }

    def list_opportunities(
        self,
        db: Session,
        *,
        filters: OpportunityFilters,
        page: int,
        page_size: int,
        sort: str,
    ) -> tuple[list[Opportunity], int]:
        items = db.scalars(
            select(Opportunity)
            .options(selectinload(Opportunity.application_record), selectinload(Opportunity.sources))
            .order_by(Opportunity.updated_at.desc())
        ).all()

        filtered = [item for item in items if _matches_filters(item, filters)]
        filtered = _sort_opportunities(filtered, sort)
        total = len(filtered)
        start = max(page - 1, 0) * page_size
        end = start + page_size
        return filtered[start:end], total

    def get_opportunity(self, db: Session, opportunity_id: uuid.UUID) -> Opportunity | None:
        return db.scalar(
            select(Opportunity)
            .options(selectinload(Opportunity.sources), selectinload(Opportunity.application_record))
            .where(Opportunity.id == opportunity_id)
        )

    def _ensure_application_record(self, opportunity: Opportunity) -> None:
        if opportunity.application_record is None:
            opportunity.application_record = ApplicationRecord(
                opportunity_id=opportunity.id,
                status=ApplicationStatus.deciding,
                notes=None,
                next_step="Review the evidence and decide whether to pursue this role.",
                contact_log=[],
            )

    def _find_existing_opportunity(
        self,
        db: Session,
        *,
        normalized_url: str | None,
        title: str,
        company_name: str,
        location: str | None,
    ) -> Opportunity | None:
        if normalized_url:
            by_url = db.scalar(select(Opportunity).where(Opportunity.normalized_url == normalized_url))
            if by_url is not None:
                return by_url

        candidates = db.scalars(
            select(Opportunity).where(
                Opportunity.title == title,
                Opportunity.company_name == company_name,
            )
        ).all()
        location_key = _compact(location)
        for candidate in candidates:
            if _compact(candidate.location) == location_key:
                return candidate
        return None

    def _upsert_source(
        self,
        db: Session,
        *,
        opportunity: Opportunity,
        origin_type: OpportunityOriginType,
        source_url: str,
        source_label: str | None,
        vendor: str | None,
        run_id: uuid.UUID | None = None,
        role_id: uuid.UUID | None = None,
        link_analysis_id: uuid.UUID | None = None,
        raw_metadata: dict[str, object] | None = None,
    ) -> OpportunitySource:
        existing = None
        for source in opportunity.sources:
            if role_id is not None and source.role_id == role_id:
                existing = source
                break
            if link_analysis_id is not None and source.link_analysis_id == link_analysis_id:
                existing = source
                break
            if source.origin_type == origin_type and source.source_url == source_url:
                existing = source
                break

        if existing is None:
            existing = OpportunitySource(
                opportunity_id=opportunity.id,
                origin_type=origin_type,
                source_url=source_url,
                source_label=source_label,
                vendor=vendor,
                run_id=run_id,
                role_id=role_id,
                link_analysis_id=link_analysis_id,
                raw_metadata=raw_metadata or {},
            )
            opportunity.sources.append(existing)
        else:
            existing.source_label = source_label
            existing.vendor = vendor
            existing.run_id = run_id
            existing.role_id = role_id
            existing.link_analysis_id = link_analysis_id
            existing.raw_metadata = raw_metadata or existing.raw_metadata
        db.add(existing)
        return existing


def serialize_batch_role(
    role: Role,
    company: Company,
    signal: RoleSignal | None,
    score: RoleScore | None,
    run: PipelineRun,
) -> SerializedBatchRole:
    return {
        "role_id": role.id,
        "run_id": run.id,
        "run_label": run.label,
        "company_name": company.name,
        "title": role.title,
        "source_url": role.source_url,
        "source_type": role.source_type,
        "location_city": role.location_city,
        "work_mode": role.work_mode.value,
        "seniority_level": role.seniority_level,
        "jd_summary": role.jd_summary,
        "responsibilities": role.responsibilities,
        "required_skills": role.required_skills,
        "nice_to_have_skills": role.nice_to_have_skills,
        "verdict": role.verdict.value,
        "weighted_score": score.weighted_score if score is not None else None,
        "dimension_scores": score.dimension_scores if score is not None else {},
        "dimension_reasoning": score.dimension_reasoning if score is not None else {},
        "dealbreakers_triggered": score.dealbreakers_triggered if score is not None else [],
        "score_confidence": score.confidence if score is not None else None,
        "compensation_min_lpa": float(signal.compensation_min_lpa) if signal and signal.compensation_min_lpa is not None else None,
        "compensation_max_lpa": float(signal.compensation_max_lpa) if signal and signal.compensation_max_lpa is not None else None,
        "compensation_source": signal.compensation_source if signal is not None else None,
        "wlb_signal": signal.wlb_signal.value if signal is not None else None,
        "wlb_notes": signal.wlb_notes if signal is not None else None,
        "ai_team_size_estimate": signal.ai_team_size_estimate if signal is not None else None,
        "ai_team_context": signal.ai_team_context if signal is not None else None,
        "recent_news": signal.recent_news if signal is not None else None,
        "updated_at": role.updated_at,
    }


def resolve_linked_resume(db: Session, opportunity: Opportunity) -> ResumeDocument | None:
    resume_id = opportunity.primary_resume_id
    if resume_id is not None:
        resume = db.scalar(select(ResumeDocument).where(ResumeDocument.id == resume_id))
        if resume is not None:
            return resume
    return db.scalar(
        select(ResumeDocument).where(ResumeDocument.linked_opportunity_id == opportunity.id)
    )


def serialize_opportunity_list_item(db: Session, opportunity: Opportunity) -> dict[str, object]:
    linked_resume = resolve_linked_resume(db, opportunity)
    application_record = opportunity.application_record
    scan_metadata = _scan_metadata(opportunity)
    return {
        "id": opportunity.id,
        "title": opportunity.title,
        "company_name": opportunity.company_name,
        "location": opportunity.location,
        "work_mode": opportunity.work_mode,
        "normalized_url": opportunity.normalized_url,
        "source_display_url": opportunity.source_display_url,
        "resolved_source_url": opportunity.resolved_source_url,
        "source_vendor": opportunity.source_vendor,
        "source_validation_status": opportunity.source_validation_status,
        "source_http_status": opportunity.source_http_status,
        "source_checked_at": opportunity.source_checked_at,
        "source_error": opportunity.source_error,
        "source_kind": opportunity.source_kind,
        "workflow_status": opportunity.workflow_status,
        "fit_verdict": opportunity.fit_verdict,
        "score_band": opportunity.score_band,
        "confidence": opportunity.confidence,
        "disagreement_level": opportunity.disagreement_level,
        "recommended_action": opportunity.recommended_action,
        "why_fit_summary": opportunity.why_fit_summary,
        "why_not_summary": opportunity.why_not_summary,
        "primary_resume_id": opportunity.primary_resume_id,
        "latest_analysis_kind": opportunity.latest_analysis_kind,
        "latest_analysis_ref_id": opportunity.latest_analysis_ref_id,
        "created_at": opportunity.created_at,
        "updated_at": opportunity.updated_at,
        "application_status": application_record.status if application_record is not None else None,
        "next_step": application_record.next_step if application_record is not None else None,
        "applied_at": application_record.applied_at if application_record is not None else None,
        "linked_resume_name": linked_resume.display_name if linked_resume is not None else None,
        "queue_stage": _queue_stage(opportunity),
        "analysis_status": _analysis_status(db, opportunity),
        "scan_score": scan_metadata.get("scan_score"),
        "role_family": scan_metadata.get("role_family"),
        "role_family_label": scan_metadata.get("role_family_label"),
        "industry_tags": scan_metadata.get("industry_tags") or [],
    }


def _matches_filters(item: Opportunity, filters: OpportunityFilters) -> bool:
    if filters.source_kind is None:
        if item.source_validation_status in {SourceValidationStatus.synthetic, SourceValidationStatus.broken}:
            return False
    if filters.workflow_status is not None and item.workflow_status != filters.workflow_status:
        return False
    if filters.source_kind is not None and item.source_kind != filters.source_kind:
        return False
    if filters.fit_verdict is not None and item.fit_verdict != filters.fit_verdict:
        return False
    if filters.recommended_action is not None:
        if item.recommended_action is None or item.recommended_action.value != filters.recommended_action:
            return False
    if filters.q:
        haystack = " ".join(
            part
            for part in [
                item.title,
                item.company_name,
                item.location or "",
                item.source_vendor or "",
                item.why_fit_summary or "",
                _metadata_search_text(item),
            ]
            if part
        ).lower()
        if not _semantic_query_matches(filters.q, haystack):
            return False
    return True


def _scan_metadata(opportunity: Opportunity) -> dict[str, object]:
    for source in opportunity.sources:
        if source.origin_type == OpportunityOriginType.market_scan:
            return source.raw_metadata or {}
    return {}


def _metadata_search_text(opportunity: Opportunity) -> str:
    metadata = _scan_metadata(opportunity)
    values: list[str] = []
    for key in ["role_family", "role_family_label", "description_preview", "department"]:
        value = metadata.get(key)
        if isinstance(value, str):
            values.append(value)
    for key in ["positive_matches", "location_matches", "industry_tags"]:
        value = metadata.get(key)
        if isinstance(value, list):
            values.extend(str(item) for item in value)
    return " ".join(values)


def _semantic_query_matches(query: str, haystack: str) -> bool:
    normalized = query.lower().strip()
    if not normalized:
        return True
    if normalized in haystack:
        return True

    location_aliases = {
        "amsterdam": ["amsterdam"],
        "aarhus": ["aarhus"],
        "bangalore": ["bangalore", "bengaluru"],
        "bengaluru": ["bangalore", "bengaluru"],
        "bergen": ["bergen"],
        "berlin": ["berlin"],
        "brazil": ["brazil"],
        "canada": ["canada"],
        "chennai": ["chennai"],
        "copenhagen": ["copenhagen"],
        "denmark": ["denmark", "copenhagen", "aarhus", "odense"],
        "eindhoven": ["eindhoven"],
        "espoo": ["espoo"],
        "finland": ["finland", "helsinki", "espoo", "tampere"],
        "france": ["france", "paris", "lyon", "toulouse"],
        "germany": ["germany", "berlin", "munich", "hamburg"],
        "gothenburg": ["gothenburg"],
        "hamburg": ["hamburg"],
        "helsinki": ["helsinki"],
        "hyderabad": ["hyderabad"],
        "india": ["india", "bangalore", "bengaluru", "mumbai", "pune", "chennai", "hyderabad"],
        "ireland": ["ireland", "dublin"],
        "lyon": ["lyon"],
        "malmo": ["malmo", "malmö"],
        "mumbai": ["mumbai"],
        "munich": ["munich", "münchen"],
        "netherlands": ["netherlands", "amsterdam", "rotterdam", "eindhoven"],
        "new york": ["new york"],
        "norway": ["norway", "oslo", "bergen", "trondheim"],
        "odense": ["odense"],
        "oslo": ["oslo"],
        "paris": ["paris"],
        "pune": ["pune"],
        "remote": ["remote"],
        "rotterdam": ["rotterdam"],
        "san francisco": ["san francisco"],
        "seattle": ["seattle"],
        "singapore": ["singapore"],
        "stockholm": ["stockholm"],
        "sweden": ["sweden", "stockholm", "gothenburg", "malmo", "malmö"],
        "tampere": ["tampere"],
        "tokyo": ["tokyo"],
        "toulouse": ["toulouse"],
        "trondheim": ["trondheim"],
        "uk": ["uk", "united kingdom", "london"],
        "united kingdom": ["uk", "united kingdom", "london"],
    }
    requested_locations = [
        aliases for location, aliases in location_aliases.items() if location in normalized
    ]
    if requested_locations and not all(
        any(alias in haystack for alias in aliases) for aliases in requested_locations
    ):
        return False

    expansions = {
        "aip": ["ai product manager", "product manager ai", "product lead", "technical product manager"],
        "aipm": ["ai product manager", "product manager ai", "product lead", "technical product manager"],
        "ai pm": ["ai product manager", "product manager ai", "product lead", "technical product manager"],
        "vertical ai": ["legal ai", "healthcare ai", "fintech ai", "insurance ai", "support automation", "vertical saas"],
        "agents": ["agent", "agentic", "workflow", "automation"],
        "rag": ["retrieval", "vector", "embedding", "search"],
    }
    location_words = {
        word for aliases in requested_locations for alias in aliases for word in alias.split()
    }
    query_terms = [
        term
        for term in normalized.replace(",", " ").split()
        if len(term) > 2 and term not in location_words
    ]
    expanded_terms = list(query_terms)
    for trigger, terms in expansions.items():
        if trigger in normalized:
            expanded_terms.extend(terms)

    if not expanded_terms:
        return False
    matched = sum(1 for term in expanded_terms if term in haystack)
    return matched >= min(2, len(expanded_terms))


def _sort_opportunities(items: Iterable[Opportunity], sort: str) -> list[Opportunity]:
    values = list(items)
    if sort == "company":
        return sorted(values, key=lambda item: (item.company_name.lower(), item.title.lower()))
    if sort == "confidence":
        return sorted(values, key=lambda item: item.confidence or 0.0, reverse=True)
    return sorted(values, key=lambda item: item.updated_at, reverse=True)


def _batch_score_band(weighted_score: float | None) -> str | None:
    if weighted_score is None:
        return None
    if weighted_score >= 70:
        return "70-100"
    if weighted_score >= 50:
        return "50-69"
    if weighted_score >= 30:
        return "30-49"
    return "0-29"


def _positive_summary(score: RoleScore) -> str:
    top_reasons = [
        reason
        for _, reason in sorted(
            score.dimension_reasoning.items(),
            key=lambda item: score.dimension_scores.get(item[0], 0),
            reverse=True,
        )[:2]
    ]
    return " ".join(top_reasons) if top_reasons else "Strongest fit signals are still being normalized."


def _risk_summary(signal: RoleSignal, score: RoleScore) -> str:
    parts: list[str] = []
    if score.dealbreakers_triggered:
        parts.append(" ".join(score.dealbreakers_triggered[:2]))
    if signal.wlb_notes:
        parts.append(signal.wlb_notes)
    if not parts:
        parts.append("Verify compensation, meeting cadence, and ownership scope before applying.")
    return " ".join(parts)


def _recommended_action_from_role(
    verdict: str, weighted_score: float | None
) -> RecommendedAction:
    del weighted_score
    if verdict == "strong_fit":
        return RecommendedAction.apply_now
    if verdict == "worth_exploring":
        return RecommendedAction.apply_with_reframing
    if verdict in {"weak_fit", "blocked"}:
        return RecommendedAction.needs_review
    return RecommendedAction.monitor


def _workflow_from_role(verdict: str) -> OpportunityWorkflowStatus:
    if verdict == "strong_fit":
        return OpportunityWorkflowStatus.ready_to_apply
    if verdict == "worth_exploring":
        return OpportunityWorkflowStatus.resume_in_progress
    return OpportunityWorkflowStatus.reviewing


def _application_status_from_role(verdict: str) -> ApplicationStatus:
    if verdict == "strong_fit":
        return ApplicationStatus.ready_to_apply
    if verdict == "worth_exploring":
        return ApplicationStatus.tailoring_resume
    return ApplicationStatus.deciding


def _default_next_step_from_role(verdict: str) -> str:
    if verdict == "strong_fit":
        return "Tailor the resume lightly and apply this week."
    if verdict == "worth_exploring":
        return "Refine the resume for this role before deciding whether to apply."
    return "Review risks and decide whether this opportunity is worth more time."


def _workflow_from_link_action(action: RecommendedAction | None) -> OpportunityWorkflowStatus:
    if action is None:
        return OpportunityWorkflowStatus.reviewing
    if action.value == "apply_now":
        return OpportunityWorkflowStatus.ready_to_apply
    if action.value == "apply_with_reframing":
        return OpportunityWorkflowStatus.resume_in_progress
    return OpportunityWorkflowStatus.reviewing


def _application_status_from_link_action(action: RecommendedAction | None) -> ApplicationStatus:
    if action is None:
        return ApplicationStatus.deciding
    if action.value == "apply_now":
        return ApplicationStatus.ready_to_apply
    if action.value == "apply_with_reframing":
        return ApplicationStatus.tailoring_resume
    return ApplicationStatus.deciding


def _queue_stage(opportunity: Opportunity) -> str:
    application_record = opportunity.application_record
    if application_record is not None:
        status = application_record.status
        if status == ApplicationStatus.tailoring_resume:
            return "tailor"
        if status == ApplicationStatus.ready_to_apply:
            return "ready"
        if status == ApplicationStatus.applied:
            return "applied"
        if status == ApplicationStatus.interviewing:
            return "interviewing"
        if status in {ApplicationStatus.rejected, ApplicationStatus.archived}:
            return "closed"
    if opportunity.workflow_status == OpportunityWorkflowStatus.archived:
        return "closed"
    return "review"


def _analysis_status(db: Session, opportunity: Opportunity) -> str | None:
    if (
        opportunity.latest_analysis_kind != OpportunityAnalysisKind.link
        or opportunity.latest_analysis_ref_id is None
    ):
        return None
    analysis = db.scalar(
        select(LinkAnalysis.status).where(LinkAnalysis.id == opportunity.latest_analysis_ref_id)
    )
    return analysis.value if analysis is not None else None


def _domain_company_fallback(url: str) -> str:
    host = urlparse(url).netloc.lower()
    parts = [part for part in host.split(".") if part not in {"www", "jobs", "boards"}]
    if not parts:
        return "Unknown company"
    return parts[0].replace("-", " ").title()


def _compact(value: str | None) -> str:
    return " ".join((value or "").lower().split())
