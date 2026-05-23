from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.models.opportunity import SourceValidationStatus
from app.services.link_analysis.extraction import COMMON_HEADERS, detect_vendor


@dataclass(frozen=True)
class SourceValidationResult:
    original_url: str
    resolved_url: str
    source_validation_status: SourceValidationStatus
    source_http_status: int | None
    source_error: str | None
    source_vendor: str | None


def _looks_like_broken_job_page(html: str) -> bool:
    if not html.strip():
        return True

    soup = BeautifulSoup(html, "html.parser")
    title = " ".join((soup.title.get_text(" ", strip=True) if soup.title else "").lower().split())
    body = " ".join(soup.get_text(" ", strip=True).lower().split())[:4000]
    combined = f"{title} {body}"
    broken_markers = {
        "404",
        "page not found",
        "job not found",
        "role not found",
        "position not found",
        "no longer available",
        "no longer accepting applications",
        "job has expired",
        "job expired",
        "job has been filled",
        "position has been filled",
        "this posting is no longer available",
        "couldn't find that job",
        "cannot be found",
    }
    return any(marker in combined for marker in broken_markers)


def _looks_like_redirected_listing_page(original_url: str, resolved_url: str, vendor: str | None) -> bool:
    if original_url == resolved_url:
        return False

    original = urlparse(original_url)
    resolved = urlparse(resolved_url)

    if "error=true" in resolved.query.lower():
        return True

    if "/jobs/" in original.path and "/jobs/" not in resolved.path:
        return True

    if vendor == "ashby" and original.path != resolved.path and resolved.path.count("/") <= 2:
        return True

    return False


def validate_public_job_url(url: str) -> SourceValidationResult:
    try:
        with httpx.Client(follow_redirects=True, timeout=20.0, headers=COMMON_HEADERS) as client:
            response = client.get(url)
        resolved_url = str(response.url)
        vendor, _ = detect_vendor(resolved_url, response.text)

        if response.status_code >= 400:
            return SourceValidationResult(
                original_url=url,
                resolved_url=resolved_url,
                source_validation_status=SourceValidationStatus.broken,
                source_http_status=response.status_code,
                source_error=f"Source returned HTTP {response.status_code}.",
                source_vendor=vendor,
            )

        content_type = response.headers.get("content-type", "").lower()
        if "html" not in content_type and "text" not in content_type:
            return SourceValidationResult(
                original_url=url,
                resolved_url=resolved_url,
                source_validation_status=SourceValidationStatus.broken,
                source_http_status=response.status_code,
                source_error="Expected a public HTML job page.",
                source_vendor=vendor,
            )

        if _looks_like_redirected_listing_page(url, resolved_url, vendor):
            return SourceValidationResult(
                original_url=url,
                resolved_url=resolved_url,
                source_validation_status=SourceValidationStatus.broken,
                source_http_status=response.status_code,
                source_error="The pasted link no longer points to a specific job posting.",
                source_vendor=vendor,
            )

        if _looks_like_broken_job_page(response.text):
            return SourceValidationResult(
                original_url=url,
                resolved_url=resolved_url,
                source_validation_status=SourceValidationStatus.broken,
                source_http_status=response.status_code,
                source_error="The link appears to be a missing or expired job page.",
                source_vendor=vendor,
            )

        return SourceValidationResult(
            original_url=url,
            resolved_url=resolved_url,
            source_validation_status=SourceValidationStatus.validated,
            source_http_status=response.status_code,
            source_error=None,
            source_vendor=vendor,
        )
    except httpx.RequestError as exc:
        return SourceValidationResult(
            original_url=url,
            resolved_url=url,
            source_validation_status=SourceValidationStatus.broken,
            source_http_status=None,
            source_error=f"Could not reach the job page: {exc}.",
            source_vendor=None,
        )
