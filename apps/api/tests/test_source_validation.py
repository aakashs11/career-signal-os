from typing import Any

from app.models.opportunity import SourceValidationStatus
from app.services.link_analysis.source_validation import validate_public_job_url


class _FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        status_code: int,
        text: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.url = url
        self.status_code = status_code
        self.text = text
        self.headers = headers or {"content-type": "text/html; charset=utf-8"}


class _FakeClient:
    def __init__(self, response: _FakeResponse, **_: Any) -> None:
        self.response = response

    def __enter__(self) -> "_FakeClient":
        return self

    def __exit__(self, *_: Any) -> None:
        return None

    def get(self, url: str) -> _FakeResponse:
        assert url.startswith("https://")
        return self.response


def test_validate_public_job_url_rejects_missing_job_page(monkeypatch: Any) -> None:
    response = _FakeResponse(
        url="https://jobs.example.com/roles/404",
        status_code=200,
        text="""
        <html>
          <head><title>Job not found</title></head>
          <body>This role is no longer available.</body>
        </html>
        """,
    )
    monkeypatch.setattr(
        "app.services.link_analysis.source_validation.httpx.Client",
        lambda *args, **kwargs: _FakeClient(response, **kwargs),
    )

    result = validate_public_job_url("https://jobs.example.com/roles/404")

    assert result.source_validation_status == SourceValidationStatus.broken
    assert result.source_error == "The link appears to be a missing or expired job page."


def test_validate_public_job_url_accepts_real_html_page(monkeypatch: Any) -> None:
    response = _FakeResponse(
        url="https://boards.greenhouse.io/example/jobs/123",
        status_code=200,
        text="""
        <html>
          <head><title>Senior Applied AI Engineer</title></head>
          <body><h1>Senior Applied AI Engineer</h1><p>Build retrieval and evaluation systems.</p></body>
        </html>
        """,
    )
    monkeypatch.setattr(
        "app.services.link_analysis.source_validation.httpx.Client",
        lambda *args, **kwargs: _FakeClient(response, **kwargs),
    )

    result = validate_public_job_url("https://boards.greenhouse.io/example/jobs/123")

    assert result.source_validation_status == SourceValidationStatus.validated
    assert result.resolved_url == "https://boards.greenhouse.io/example/jobs/123"
    assert result.source_http_status == 200


def test_validate_public_job_url_rejects_redirected_job_board(monkeypatch: Any) -> None:
    response = _FakeResponse(
        url="https://job-boards.greenhouse.io/example?error=true",
        status_code=200,
        text="""
        <html>
          <head><title>Jobs at Example</title></head>
          <body><h1>Join Example</h1></body>
        </html>
        """,
    )
    monkeypatch.setattr(
        "app.services.link_analysis.source_validation.httpx.Client",
        lambda *args, **kwargs: _FakeClient(response, **kwargs),
    )

    result = validate_public_job_url("https://job-boards.greenhouse.io/example/jobs/404")

    assert result.source_validation_status == SourceValidationStatus.broken
    assert result.source_error == "The pasted link no longer points to a specific job posting."
