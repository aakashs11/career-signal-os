from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.report import GeneratedReport
from app.models.role import FitVerdict, Role
from app.models.run import PipelineRun
from app.models.score import RoleScore
from app.models.signal import RoleSignal


def _tier_name(verdict: FitVerdict) -> str:
    mapping = {
        FitVerdict.strong_fit: "Tier 1 — Apply This Week",
        FitVerdict.worth_exploring: "Tier 2 — Apply Within 2 Weeks",
        FitVerdict.weak_fit: "Tier 3 — Monitor",
        FitVerdict.skip: "Tier 4 — Skip",
        FitVerdict.blocked: "Tier 4 — Skip (Dealbreaker)",
    }
    return mapping[verdict]


def run_stage_6(db: Session, run: PipelineRun) -> GeneratedReport:
    rows = db.execute(
        select(Role, Company, RoleScore, RoleSignal)
        .join(Company, Company.id == Role.company_id)
        .join(RoleScore, RoleScore.role_id == Role.id)
        .join(RoleSignal, RoleSignal.role_id == Role.id)
        .where(Role.run_id == run.id)
        .order_by(RoleScore.weighted_score.desc())
    ).all()

    lines: list[str] = []
    scored_50_plus = sum(1 for _, _, score, _ in rows if score.weighted_score >= 50)
    company_count = len({company.id for _, company, _, _ in rows})

    lines.append(f"# Career Signal OS Report — {run.label}")
    lines.append(f"## Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(
        f"## Summary: {company_count} companies researched, {len(rows)} roles found, {scored_50_plus} scored 50+"
    )
    lines.append("")
    lines.append("### Executive Summary")

    top5 = rows[:5]
    if top5:
        for role, company, score, signal in top5:
            comp = (
                f"{float(signal.compensation_min_lpa):.0f}-{float(signal.compensation_max_lpa):.0f} LPA"
                if signal.compensation_min_lpa and signal.compensation_max_lpa
                else "Unknown"
            )
            lines.append(
                f"- {company.name} — {role.title} ({score.weighted_score}/100, {comp}): "
                "High alignment on LLM product ownership and shipping cadence."
            )
    else:
        lines.append("- No roles scored yet.")

    lines.append("")
    tiered: dict[str, list[tuple[Role, Company, RoleScore, RoleSignal]]] = {}
    for role, company, score, signal in rows:
        verdict = role.verdict
        tiered.setdefault(_tier_name(verdict), []).append((role, company, score, signal))

    for tier in [
        "Tier 1 — Apply This Week",
        "Tier 2 — Apply Within 2 Weeks",
        "Tier 3 — Monitor",
        "Tier 4 — Skip",
        "Tier 4 — Skip (Dealbreaker)",
    ]:
        items = tiered.get(tier, [])
        if not items:
            continue
        lines.append(f"### {tier}")
        lines.append("| Company | Role | Score | Location | Comp Estimate | Apply URL |")
        lines.append("|---|---|---:|---|---|---|")
        for role, company, score, signal in items:
            comp = (
                f"{float(signal.compensation_min_lpa):.0f}-{float(signal.compensation_max_lpa):.0f}"
                if signal.compensation_min_lpa and signal.compensation_max_lpa
                else "Unknown"
            )
            lines.append(
                f"| {company.name} | {role.title} | {score.weighted_score:.1f} | "
                f"{role.location_city or 'Unknown'} ({role.work_mode.value}) | {comp} LPA | {role.source_url} |"
            )
        lines.append("")

    markdown_body = "\n".join(lines)

    existing = db.scalar(select(GeneratedReport).where(GeneratedReport.run_id == run.id))
    if existing:
        existing.markdown_body = markdown_body
        report = existing
    else:
        report = GeneratedReport(run_id=run.id, markdown_body=markdown_body)
        db.add(report)

    db.flush()
    return report
