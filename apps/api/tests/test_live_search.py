from typing import Any

from fastapi.testclient import TestClient

from app.main import app
from app.services.live_search import (
    LiveSearchQuery,
    _news_signal_links,
    _official_portal_links,
    _search_google_jobs,
    _search_reddit_signals,
    _source_discovery_links,
    run_live_search,
)

client = TestClient(app)


class _FakeResponse:
    def __init__(self, payload: dict[str, Any], *, status_code: int = 200) -> None:
        self.payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self) -> dict[str, Any]:
        return self.payload


class _FakeClient:
    def __init__(self, payload_by_url: dict[str, dict[str, Any]], calls: list[tuple[str, dict[str, Any]]], **_: Any) -> None:
        self.payload_by_url = payload_by_url
        self.calls = calls

    def __enter__(self) -> "_FakeClient":
        return self

    def __exit__(self, *_: Any) -> None:
        return None

    def get(self, url: str, params: dict[str, Any] | None = None) -> _FakeResponse:
        self.calls.append((url, params or {}))
        payload = self.payload_by_url.get(url)
        if payload is None:
            return _FakeResponse({}, status_code=404)
        return _FakeResponse(payload)


def test_google_jobs_prefers_apply_option_link(monkeypatch: Any) -> None:
    class _Settings:
        serpapi_api_key = "test-key"

    calls: list[tuple[str, dict[str, Any]]] = []
    payload = {
        "jobs_results": [
            {
                "title": "Principal Gen AI Product Manager",
                "company_name": "Experian",
                "location": "Mumbai, Maharashtra, India",
                "via": "Experian",
                "description": "Shape GenAI product strategy.",
                "share_link": "https://example.com/share-only",
                "detected_extensions": {"posted_at": "8 days ago"},
                "apply_options": [
                    {"title": "Apply on Experian", "link": "https://jobs.example.com/experian-ai-pm"}
                ],
            }
        ]
    }
    monkeypatch.setattr("app.services.live_search.get_settings", lambda: _Settings())
    monkeypatch.setattr(
        "app.services.live_search.httpx.Client",
        lambda **kwargs: _FakeClient({"https://serpapi.com/search.json": payload}, calls, **kwargs),
    )

    jobs, status = _search_google_jobs(query="AI product manager", location="Mumbai", remote=False)

    assert status["status"] == "ok"
    assert jobs[0]["url"] == "https://jobs.example.com/experian-ai-pm"
    assert jobs[0]["title"] == "Principal Gen AI Product Manager"
    assert calls[0][1]["engine"] == "google_jobs"
    assert "Mumbai" in calls[0][1]["q"]


def test_google_jobs_paginates_when_more_results_are_requested(monkeypatch: Any) -> None:
    class _Settings:
        serpapi_api_key = "test-key"

    def _job(index: int) -> dict[str, Any]:
        return {
            "title": f"AI Product Manager {index}",
            "company_name": f"Company {index}",
            "location": "Mumbai",
            "via": "Google Jobs",
            "share_link": f"https://example.com/jobs/{index}",
            "description": "Build AI products.",
        }

    calls: list[tuple[str, dict[str, Any]]] = []
    payload_by_token = {
        None: {
            "jobs_results": [_job(index) for index in range(1, 11)],
            "serpapi_pagination": {"next_page_token": "page-2"},
        },
        "page-2": {
            "jobs_results": [_job(index) for index in range(11, 21)],
            "serpapi_pagination": {"next_page_token": "page-3"},
        },
        "page-3": {
            "jobs_results": [_job(index) for index in range(21, 31)],
            "serpapi_pagination": {},
        },
    }

    class _PaginatedClient:
        def __init__(self, **_: Any) -> None:
            pass

        def __enter__(self) -> "_PaginatedClient":
            return self

        def __exit__(self, *_: Any) -> None:
            return None

        def get(self, url: str, params: dict[str, Any] | None = None) -> _FakeResponse:
            calls.append((url, params or {}))
            return _FakeResponse(payload_by_token[(params or {}).get("next_page_token")])

    monkeypatch.setattr("app.services.live_search.get_settings", lambda: _Settings())
    monkeypatch.setattr("app.services.live_search.httpx.Client", lambda **kwargs: _PaginatedClient(**kwargs))

    jobs, status = _search_google_jobs(
        query="AI product manager",
        location="Mumbai",
        remote=False,
        max_results=25,
    )

    assert len(jobs) == 25
    assert jobs[-1]["title"] == "AI Product Manager 25"
    assert calls[0][1].get("next_page_token") is None
    assert calls[1][1]["next_page_token"] == "page-2"
    assert calls[2][1]["next_page_token"] == "page-3"
    assert status["message"] == "25 results returned across 3 SerpAPI request(s)."


def test_google_jobs_reports_missing_serpapi_key(monkeypatch: Any) -> None:
    class _Settings:
        serpapi_api_key = None

    monkeypatch.setattr("app.services.live_search.get_settings", lambda: _Settings())

    jobs, status = _search_google_jobs(query="AI product manager", location="Mumbai", remote=False)

    assert jobs == []
    assert status["status"] == "not_configured"


def test_reddit_search_parses_recent_signal_posts(monkeypatch: Any) -> None:
    calls: list[tuple[str, dict[str, Any]]] = []
    payload = {
        "data": {
            "children": [
                {
                    "data": {
                        "title": "Mumbai startup hiring AI PMs",
                        "subreddit_name_prefixed": "r/startups",
                        "permalink": "/r/startups/comments/abc/mumbai_startup_hiring/",
                        "score": 42,
                        "num_comments": 9,
                        "created_utc": 1760000000,
                        "selftext": "Founder says the company is hiring product people.",
                    }
                }
            ]
        }
    }
    monkeypatch.setattr(
        "app.services.live_search.httpx.Client",
        lambda **kwargs: _FakeClient({"https://www.reddit.com/search.json": payload}, calls, **kwargs),
    )

    posts, status = _search_reddit_signals(query="AI product manager", location="Mumbai")

    assert status["status"] == "ok"
    assert posts[0]["url"] == "https://www.reddit.com/r/startups/comments/abc/mumbai_startup_hiring/"
    assert posts[0]["score"] == 42
    assert "hiring" in calls[0][1]["q"]


def test_reddit_search_degrades_to_link_only_when_blocked(monkeypatch: Any) -> None:
    class _BlockedClient:
        def __init__(self, **_: Any) -> None:
            pass

        def __enter__(self) -> "_BlockedClient":
            return self

        def __exit__(self, *_: Any) -> None:
            return None

        def get(self, *_: Any, **__: Any) -> _FakeResponse:
            return _FakeResponse({}, status_code=429)

    monkeypatch.setattr("app.services.live_search.httpx.Client", lambda **kwargs: _BlockedClient(**kwargs))

    posts, status = _search_reddit_signals(query="AI product manager", location="Mumbai")

    assert posts == []
    assert status["status"] == "link_only"


def test_portal_and_news_links_are_absolute_and_query_aware() -> None:
    portals = _official_portal_links("AI product manager", "Germany", None)
    news_links = _news_signal_links("AI product manager", "Mumbai")
    source_links = _source_discovery_links("AI product manager", "Mumbai")

    assert portals
    assert all(item["url"].startswith("https://") for item in portals)
    assert any(item["country"] == "Germany" for item in portals)
    assert all(item["url"].startswith("https://") for item in news_links)
    assert any("reddit.com" in item["url"] for item in news_links)
    assert any("AI+product+manager" in item["url"] for item in news_links)
    assert all(item["url"].startswith("https://") for item in source_links)
    assert any(item["source"] == "LinkedIn Jobs" for item in source_links)
    assert any("jobs.ashbyhq.com" in item["url"] for item in source_links)


def test_official_portals_include_expanded_european_country_coverage() -> None:
    portals = _official_portal_links("AI product manager", "Ireland", None)

    assert any(item["country"] == "Ireland" for item in portals)
    assert any(item["source"] == "JobsIreland" for item in portals)


def test_official_portals_infer_country_from_city() -> None:
    portals = _official_portal_links("AI product manager", "Mumbai", None)

    assert any(item["country"] == "India" for item in portals)
    assert any(item["source"] == "National Career Service" for item in portals)


def test_run_live_search_returns_all_discovery_surfaces(monkeypatch: Any) -> None:
    monkeypatch.setattr(
        "app.services.live_search._search_google_jobs",
        lambda **_: ([{"title": "AI PM", "company": "Example", "location": "Mumbai", "source": "Google Jobs", "url": "https://example.com", "posted_at": "", "description": ""}], {"source": "Google Jobs via SerpAPI", "status": "ok", "message": "1 result"}),
    )
    monkeypatch.setattr(
        "app.services.live_search._search_reddit_signals",
        lambda **_: ([], {"source": "Reddit", "status": "link_only", "message": "blocked"}),
    )

    result = run_live_search(LiveSearchQuery(query="AI product manager", location="Mumbai"))

    assert result["job_results"]
    assert result["official_portals"]
    assert result["news_signals"]
    assert result["source_links"]
    assert result["source_status"][0]["status"] == "ok"


def test_live_search_api_requires_query() -> None:
    response = client.post("/api/opportunities/live-search", json={"query": "   "})

    assert response.status_code == 400
    assert response.json()["detail"] == "Query is required for live search."


def test_live_search_api_returns_backend_result(monkeypatch: Any) -> None:
    def _fake_live_search(payload: LiveSearchQuery) -> dict[str, Any]:
        assert payload.query == "AI product manager"
        assert payload.location == "Mumbai"
        assert payload.max_results == 30
        return {
            "searched_at": "2026-05-22T00:00:00+00:00",
            "job_results": [],
            "source_status": [{"source": "Google Jobs via SerpAPI", "status": "not_configured", "message": "No key"}],
            "official_portals": [
                {
                    "country": "India",
                    "source": "National Career Service",
                    "url": "https://www.ncs.gov.in/job-seeker/Pages/Search.aspx",
                    "coverage": "Official Indian national career service job search.",
                    "search_url": "https://www.ncs.gov.in/job-seeker/Pages/Search.aspx",
                    "suggested_query": "AI product manager Mumbai",
                }
            ],
            "reddit_signals": [],
            "news_signals": [],
            "source_links": [],
        }

    monkeypatch.setattr("app.api.routes.opportunities.run_live_search", _fake_live_search)

    response = client.post(
        "/api/opportunities/live-search",
        json={"query": "AI product manager", "location": "Mumbai", "remote": False, "max_results": 30},
    )

    assert response.status_code == 200
    assert response.json()["official_portals"][0]["country"] == "India"
