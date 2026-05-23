from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.role import FitVerdict, Role
from app.models.run import PipelineRun
from app.models.score import RoleScore


def run_stage_5(db: Session, run: PipelineRun) -> int:
    rows = db.execute(
        select(Role, RoleScore)
        .join(RoleScore, RoleScore.role_id == Role.id)
        .where(Role.run_id == run.id)
        .order_by(RoleScore.weighted_score.desc())
    ).all()

    updated = 0
    for role, score in rows:
        if role.age_days and role.age_days > 60 and role.verdict in {
            FitVerdict.strong_fit,
            FitVerdict.worth_exploring,
        }:
            role.verdict = FitVerdict.weak_fit
            score.dimension_reasoning["shipping_speed"] = "Role may be stale (>60 days old)."
            updated += 1

    db.flush()
    return updated
