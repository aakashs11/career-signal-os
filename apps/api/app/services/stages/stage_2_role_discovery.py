from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.role import Role, WorkMode
from app.models.run import PipelineRun
from app.services.seed_data import ROLE_TEMPLATES


def _default_work_mode(company_name: str) -> WorkMode:
    remote_friendly = {"Glean", "InVideo", "BrowserStack", "Postman"}
    if company_name in remote_friendly:
        return WorkMode.remote
    return WorkMode.hybrid


def run_stage_2(db: Session, run: PipelineRun) -> int:
    companies = db.scalars(select(Company).where(Company.run_id == run.id).order_by(Company.name)).all()
    created = 0

    for idx, company in enumerate(companies):
        for template_idx, template in enumerate(ROLE_TEMPLATES):
            role = Role(
                run_id=run.id,
                company_id=company.id,
                title=template["title"],
                location_city=company.india_office_location,
                work_mode=_default_work_mode(company.name),
                seniority_level=template["seniority_level"],
                jd_summary=(
                    "Own LLM product workflows end-to-end, build retrieval/evaluation pipelines, "
                    "and ship customer-visible AI capabilities quickly."
                ),
                responsibilities=template["responsibilities"],
                required_skills=template["required_skills"],
                nice_to_have_skills=template["nice_to_have_skills"],
                source_url=f"{company.source_url.rstrip('/')}/careers",
                source_type="seed_catalog",
                posted_at=date.today() - timedelta(days=(idx + template_idx) % 35),
                age_days=(idx + template_idx) % 35,
            )
            db.add(role)
            created += 1

    db.flush()
    return created
