from __future__ import annotations

import uuid
from contextlib import suppress

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.link_analysis import (
    AnalysisEvidence,
    CouncilBallot,
    CouncilRun,
    LinkAnalysis,
    LinkAnalysisStatus,
    NormalizedJobPosting,
    PersonaRecommendation,
)
from app.services.link_analysis.extraction import (
    fetch_and_extract_job,
    heuristic_risks_from_posting,
)
from app.services.link_analysis.review import review_job
from app.services.opportunity_projection import OpportunityProjectionService

projection_service = OpportunityProjectionService()


class LinkAnalysisOrchestrator:
    def execute(self, analysis_id: uuid.UUID) -> None:
        with SessionLocal() as db:
            analysis = db.scalar(select(LinkAnalysis).where(LinkAnalysis.id == analysis_id))
            if analysis is None:
                return

            analysis.status = LinkAnalysisStatus.running
            analysis.current_stage = "classify_fetch"
            analysis.progress_percent = 8.0
            analysis.stage_notes = "Fetching the job page and classifying the source."
            db.commit()

            try:
                extracted = fetch_and_extract_job(analysis.source_url)
                analysis = db.scalar(select(LinkAnalysis).where(LinkAnalysis.id == analysis_id))
                if analysis is None:
                    return

                self._reset_children(db, analysis)

                analysis.normalized_url = extracted.normalized_url
                analysis.vendor = extracted.vendor
                analysis.fetch_strategy = extracted.fetch_strategy
                analysis.current_stage = "normalize_posting"
                analysis.progress_percent = 32.0
                analysis.stage_notes = "Normalizing job details into a structured posting."

                analysis.posting = NormalizedJobPosting(
                    analysis_id=analysis.id,
                    vendor=extracted.vendor,
                    title=extracted.title,
                    company=extracted.company,
                    location=extracted.location,
                    work_mode=extracted.work_mode,
                    employment_type=extracted.employment_type,
                    seniority=extracted.seniority,
                    compensation_text=extracted.compensation_text,
                    posted_at_raw=extracted.posted_at_raw,
                    jd_summary=extracted.jd_summary,
                    responsibilities=extracted.responsibilities,
                    required_skills=extracted.required_skills,
                    preferred_skills=extracted.preferred_skills,
                    raw_text=extracted.raw_text,
                    extraction_confidence=extracted.extraction_confidence,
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
                    for item in extracted.evidence
                ]
                db.commit()

                heuristic_risks, heuristic_evidence = heuristic_risks_from_posting(extracted)
                analysis = db.scalar(select(LinkAnalysis).where(LinkAnalysis.id == analysis_id))
                if analysis is None:
                    return
                analysis.current_stage = "heuristic_checks"
                analysis.progress_percent = 48.0
                analysis.stage_notes = "Checking for timezone, support, and client-facing risks."
                analysis.evidence_items.extend(
                    [
                        AnalysisEvidence(
                            analysis_id=analysis.id,
                            kind=item.kind,
                            label=item.label,
                            snippet=item.snippet,
                            source_locator=item.source_locator,
                            confidence=item.confidence,
                        )
                        for item in heuristic_evidence
                    ]
                )
                db.commit()

                analysis = db.scalar(select(LinkAnalysis).where(LinkAnalysis.id == analysis_id))
                if analysis is None:
                    return
                analysis.current_stage = "council_deliberation"
                analysis.progress_percent = 72.0
                analysis.stage_notes = "Reviewing fit and summarizing the next action."
                db.commit()

                review = review_job(
                    extracted,
                    heuristic_risks,
                    analysis.target_persona_override,
                )

                analysis = db.scalar(select(LinkAnalysis).where(LinkAnalysis.id == analysis_id))
                if analysis is None:
                    return

                analysis.verdict = review.verdict
                analysis.score_band = review.score_band
                analysis.confidence = review.confidence
                analysis.disagreement_level = review.disagreement_level
                analysis.recommended_next_action = review.recommended_next_action
                analysis.why_fit_summary = review.why_fit_summary
                analysis.why_not_summary = review.why_not_summary
                analysis.top_strengths = review.top_strengths
                analysis.blocking_risks = review.blocking_risks
                analysis.key_questions = review.key_questions
                analysis.recommended_steps = review.recommended_steps
                analysis.current_stage = "finalize"
                analysis.progress_percent = 92.0
                analysis.stage_notes = "Preparing evidence, personas, and final recommendation."

                if review.mode == "council" and review.disagreement_level is not None:
                    analysis.council_run = CouncilRun(
                        analysis_id=analysis.id,
                        protocol="debate",
                        models_used=review.models_used,
                        chairman_model=review.models_used[0]["model"] if review.models_used else None,
                        confidence=review.confidence,
                        disagreement_level=review.disagreement_level,
                        consensus_summary=review.consensus_summary,
                        dissent_summary=review.dissent_summary,
                        latency_ms=review.latency_ms,
                        raw_result=review.raw_result,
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
                            for ballot in review.ballots
                        ],
                    )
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
                    for persona in review.personas
                ]
                analysis.status = LinkAnalysisStatus.completed
                analysis.current_stage = "completed"
                analysis.progress_percent = 100.0
                analysis.stage_notes = "Analysis complete."
                projection_service.upsert_from_link_analysis(db, analysis)
                db.commit()
            except Exception as exc:  # noqa: BLE001
                with suppress(Exception):
                    analysis = db.scalar(select(LinkAnalysis).where(LinkAnalysis.id == analysis_id))
                    if analysis is not None:
                        analysis.status = LinkAnalysisStatus.failed
                        analysis.stage_notes = f"Analysis failed: {exc}"
                        analysis.current_stage = "failed"
                        db.commit()

    @staticmethod
    def _reset_children(db: Session, analysis: LinkAnalysis) -> None:
        for evidence_item in list(analysis.evidence_items):
            db.delete(evidence_item)
        for persona in list(analysis.personas):
            db.delete(persona)
        if analysis.posting is not None:
            db.delete(analysis.posting)
        if analysis.council_run is not None:
            db.delete(analysis.council_run)
        db.flush()
