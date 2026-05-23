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
        f"sqlite+pysqlite:///{tmp_path / 'saved-searches.db'}",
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


def test_saved_searches_can_be_created_listed_and_updated(client: TestClient) -> None:
    create_response = client.post(
        "/api/saved-searches",
        json={
            "label": "AI PM Mumbai",
            "query": "AI product manager",
            "location": "Mumbai",
            "country": "India",
            "remote": False,
            "max_results": 20,
        },
    )

    assert create_response.status_code == 201
    created = create_response.json()
    assert created["label"] == "AI PM Mumbai"
    assert created["run_count"] == 0
    assert created["last_run_at"] is None
    assert created["active"] is True

    list_response = client.get("/api/saved-searches")
    assert list_response.status_code == 200
    assert [item["label"] for item in list_response.json()["items"]] == ["AI PM Mumbai"]

    update_response = client.patch(
        f"/api/saved-searches/{created['id']}",
        json={"label": "AI PM India", "active": False},
    )

    assert update_response.status_code == 200
    updated = update_response.json()
    assert updated["label"] == "AI PM India"
    assert updated["active"] is False

    hidden_response = client.get("/api/saved-searches")
    assert hidden_response.json()["items"] == []

    inactive_response = client.get("/api/saved-searches?include_inactive=true")
    assert [item["label"] for item in inactive_response.json()["items"]] == ["AI PM India"]


def test_saved_search_run_updates_freshness_metadata(client: TestClient, monkeypatch) -> None:
    created = client.post(
        "/api/saved-searches",
        json={
            "label": "Agent workflows Europe",
            "query": "agent workflows product",
            "location": "Europe",
            "country": "",
            "remote": True,
            "max_results": 10,
        },
    ).json()

    def fake_live_search(payload):
        assert payload.query == "agent workflows product"
        assert payload.location == "Europe"
        assert payload.remote is True
        return {
            "searched_at": "2026-05-23T10:00:00+00:00",
            "job_results": [
                {
                    "title": "AI Product Lead",
                    "company": "Example AI",
                    "location": "Remote Europe",
                    "source": "Google Jobs",
                    "url": "https://example.com/job",
                    "posted_at": "Today",
                    "description": "Own agent workflow products.",
                }
            ],
            "source_status": [{"source": "Google Jobs via SerpAPI", "status": "ok", "message": "ok"}],
            "official_portals": [],
            "reddit_signals": [],
            "news_signals": [],
            "source_links": [],
        }

    monkeypatch.setattr("app.api.routes.saved_searches.run_live_search", fake_live_search)

    run_response = client.post(f"/api/saved-searches/{created['id']}/run")

    assert run_response.status_code == 200
    payload = run_response.json()
    assert payload["saved_search"]["run_count"] == 1
    assert payload["saved_search"]["last_result_count"] == 1
    assert payload["saved_search"]["last_run_status"] == "ok"
    assert payload["saved_search"]["last_run_at"] is not None
    assert payload["result"]["job_results"][0]["company"] == "Example AI"
