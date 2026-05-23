import uuid

from app.models.company import Company, CompanyStage
from app.models.role import Role, WorkMode
from app.models.signal import RoleSignal, WlbSignal
from app.services.scoring import score_role


def _base_company() -> Company:
    return Company(
        id=uuid.uuid4(),
        run_id=uuid.uuid4(),
        name="TestCo",
        hq_location="Bengaluru",
        india_office_location="Bangalore",
        stage=CompanyStage.series_c,
        funding_usd_millions=100,
        employee_band="100-500",
        one_liner="India scale AI product",
        relevance_reason="",
        source_url="https://example.com",
    )


def _base_role(company_id: uuid.UUID) -> Role:
    return Role(
        id=uuid.uuid4(),
        run_id=uuid.uuid4(),
        company_id=company_id,
        title="Senior Applied AI Engineer",
        location_city="Bangalore",
        work_mode=WorkMode.hybrid,
        seniority_level="senior",
        jd_summary="Own end-to-end LLM and RAG delivery.",
        responsibilities=["Build and ship user-facing AI features"],
        required_skills=["Python", "RAG", "LLM"],
        nice_to_have_skills=["Promptfoo"],
        source_url="https://example.com/careers",
        source_type="test",
    )


def test_scoring_strong_fit_with_high_comp() -> None:
    company = _base_company()
    role = _base_role(company.id)
    signal = RoleSignal(
        id=uuid.uuid4(),
        role_id=role.id,
        compensation_min_lpa=52,
        compensation_max_lpa=70,
        compensation_source="test",
        wlb_signal=WlbSignal.good,
        confidence=0.9,
    )

    outcome = score_role(role=role, company=company, signal=signal)

    assert outcome.weighted_score >= 70
    assert outcome.verdict.value == "strong_fit"
    assert outcome.dealbreakers == []


def test_scoring_blocks_below_floor_comp() -> None:
    company = _base_company()
    role = _base_role(company.id)
    signal = RoleSignal(
        id=uuid.uuid4(),
        role_id=role.id,
        compensation_min_lpa=26,
        compensation_max_lpa=35,
        compensation_source="test",
        wlb_signal=WlbSignal.good,
        confidence=0.9,
    )

    outcome = score_role(role=role, company=company, signal=signal)

    assert outcome.weighted_score == 0
    assert outcome.verdict.value == "blocked"
    assert any("Compensation below 40 LPA" in blocker for blocker in outcome.dealbreakers)
