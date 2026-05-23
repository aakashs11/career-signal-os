from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company, CompanyStage
from app.models.role import Role
from app.models.run import PipelineRun
from app.models.signal import RoleSignal, WlbSignal


def _comp_band_lpa(stage: CompanyStage, seniority: str | None) -> tuple[float, float]:
    if stage in {CompanyStage.series_c, CompanyStage.pre_ipo, CompanyStage.public}:
        floor, ceil = 42.0, 72.0
    elif stage in {CompanyStage.series_b, CompanyStage.private}:
        floor, ceil = 36.0, 58.0
    else:
        floor, ceil = 28.0, 48.0

    if seniority == "senior":
        floor += 6.0
        ceil += 8.0

    return floor, ceil


def _wlb_signal(employee_band: str | None) -> WlbSignal:
    if employee_band in {"100-500", "500-1000"}:
        return WlbSignal.good
    if employee_band == "1000+":
        return WlbSignal.mixed
    return WlbSignal.unknown


def _team_size_estimate(employee_band: str | None) -> int | None:
    mapping = {
        "20-100": 6,
        "100-500": 14,
        "500-1000": 28,
        "1000+": 45,
        "5000+": 80,
    }
    if employee_band is None:
        return None
    return mapping.get(employee_band)


def run_stage_3(db: Session, run: PipelineRun) -> int:
    rows = db.execute(
        select(Role, Company)
        .join(Company, Company.id == Role.company_id)
        .where(Role.run_id == run.id)
        .order_by(Role.created_at)
    ).all()

    created = 0
    for role, company in rows:
        min_lpa, max_lpa = _comp_band_lpa(company.stage, role.seniority_level)
        signal = RoleSignal(
            role_id=role.id,
            compensation_min_lpa=min_lpa,
            compensation_max_lpa=max_lpa,
            compensation_source="seed_estimator_v1",
            wlb_signal=_wlb_signal(company.employee_band),
            wlb_notes="Derived from employee band and growth-stage assumptions; verify in interview.",
            ai_team_size_estimate=_team_size_estimate(company.employee_band),
            ai_team_context="AI team estimate generated from company size heuristics.",
            recent_news="Not fetched in local deterministic mode.",
            confidence=0.52,
        )
        db.add(signal)
        created += 1

    db.flush()
    return created
