from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.models import Opportunity  # noqa: F401 - ensures model metadata is registered.


@pytest.fixture
def client(tmp_path) -> Generator[TestClient, None, None]:
    engine = create_engine(
        f"sqlite+pysqlite:///{tmp_path / 'company-leads.db'}",
        future=True,
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(bind=engine, class_=Session, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)

    def override_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db_session] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_company_leads_can_be_created_listed_and_updated(client: TestClient) -> None:
    create_response = client.post(
        "/api/company-leads",
        json={
            "company_name": "Example AI",
            "signal_title": "Example AI raises Series A",
            "signal_summary": "Funding signal that may indicate hiring.",
            "source_url": "https://example.com/news",
            "source_type": "news",
            "confidence": 0.62,
            "career_page_url": "https://example.com/careers",
        },
    )

    assert create_response.status_code == 201
    created = create_response.json()
    assert created["company_name"] == "Example AI"
    assert created["status"] == "new"
    assert created["confidence"] == 0.62
    assert created["opportunity_id"] is None

    list_response = client.get("/api/company-leads")
    assert list_response.status_code == 200
    assert [item["company_name"] for item in list_response.json()["items"]] == ["Example AI"]

    update_response = client.patch(
        f"/api/company-leads/{created['id']}",
        json={"status": "researching", "notes": "Check careers page weekly."},
    )

    assert update_response.status_code == 200
    updated = update_response.json()
    assert updated["status"] == "researching"
    assert updated["notes"] == "Check careers page weekly."


def test_company_lead_can_be_promoted_to_opportunity(client: TestClient) -> None:
    created = client.post(
        "/api/company-leads",
        json={
            "company_name": "Example AI",
            "signal_title": "Example AI hiring thread",
            "signal_summary": "Community signal.",
            "source_url": "https://example.com/reddit",
            "source_type": "reddit",
            "confidence": 0.5,
        },
    ).json()

    promote_response = client.post(
        f"/api/company-leads/{created['id']}/promote",
        json={
            "title": "AI Product Manager",
            "job_url": "https://example.com/jobs/ai-pm",
            "location": "Remote Europe",
            "description": "Own AI product workflows.",
        },
    )

    assert promote_response.status_code == 201
    payload = promote_response.json()
    assert payload["lead"]["status"] == "promoted"
    assert payload["lead"]["opportunity_id"] == payload["opportunity_id"]

    opportunity_response = client.get(f"/api/opportunities/{payload['opportunity_id']}")
    assert opportunity_response.status_code == 200
    opportunity = opportunity_response.json()["opportunity"]
    assert opportunity["title"] == "AI Product Manager"
    assert opportunity["company_name"] == "Example AI"
    assert opportunity["source_kind"] == "market_scan"
