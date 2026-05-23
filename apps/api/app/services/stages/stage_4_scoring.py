from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.role import Role
from app.models.run import PipelineRun
from app.models.score import RoleScore
from app.models.signal import RoleSignal
from app.services.scoring import score_role


def run_stage_4(db: Session, run: PipelineRun) -> int:
    rows = db.execute(
        select(Role, Company, RoleSignal)
        .join(Company, Company.id == Role.company_id)
        .join(RoleSignal, RoleSignal.role_id == Role.id)
        .where(Role.run_id == run.id)
    ).all()

    created = 0
    weights = {k: int(v) for k, v in run.rubric_weights.items()} if run.rubric_weights else {}

    for role, company, signal in rows:
        outcome = score_role(role=role, company=company, signal=signal, custom_weights=weights)
        role.verdict = outcome.verdict

        existing = db.scalar(select(RoleScore).where(RoleScore.role_id == role.id))
        if existing:
            existing.weighted_score = outcome.weighted_score
            existing.dimension_scores = outcome.dimension_scores
            existing.dimension_reasoning = outcome.dimension_reasoning
            existing.dealbreakers_triggered = outcome.dealbreakers
            existing.confidence = outcome.confidence
        else:
            db.add(
                RoleScore(
                    role_id=role.id,
                    weighted_score=outcome.weighted_score,
                    dimension_scores=outcome.dimension_scores,
                    dimension_reasoning=outcome.dimension_reasoning,
                    dealbreakers_triggered=outcome.dealbreakers,
                    confidence=outcome.confidence,
                )
            )
            created += 1

    db.flush()
    return created
