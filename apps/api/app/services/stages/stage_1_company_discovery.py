from sqlalchemy.orm import Session

from app.models.company import Company, CompanyStage
from app.models.run import PipelineRun
from app.services.seed_data import iter_seed_companies


def run_stage_1(db: Session, run: PipelineRun) -> int:
    created = 0
    for seed in iter_seed_companies():
        company = Company(
            run_id=run.id,
            name=seed.name,
            hq_location=seed.hq_location,
            india_office_location=seed.india_office_location,
            stage=CompanyStage(seed.stage) if seed.stage in CompanyStage._value2member_map_ else CompanyStage.unknown,
            funding_usd_millions=seed.funding_usd_millions,
            employee_band=seed.employee_band,
            one_liner=seed.one_liner,
            relevance_reason="Potential LLM/RAG product engineering scope in India office",
            source_url=seed.source_url,
        )
        db.add(company)
        created += 1

    db.flush()
    return created
