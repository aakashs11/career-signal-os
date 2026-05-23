from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import yaml
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.opportunity import (
    ApplicationRecord,
    ApplicationStatus,
    Opportunity,
    OpportunityOriginType,
    OpportunitySource,
    OpportunitySourceKind,
    OpportunityWorkflowStatus,
    SourceValidationStatus,
)


@dataclass(frozen=True)
class SourceConfig:
    provider: str
    company: str
    slug: str


@dataclass(frozen=True)
class FilterConfig:
    positive: list[str]
    negative: list[str]
    locations: list[str]
    semantic_profiles: dict[str, list[str]]
    semantic_labels: dict[str, str]


@dataclass(frozen=True)
class ScannedJob:
    provider: str
    company: str
    title: str
    location: str | None
    source_url: str
    description: str
    department: str | None = None
    posted_at_raw: str | None = None
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class JobScanResult:
    scanned_sources: int
    fetched_jobs: int
    matched_jobs: int
    created: int
    updated: int
    skipped: int
    errors: list[str]


def scan_configured_sources(db: Session, config_path: str | None = None) -> JobScanResult:
    config = _load_scan_config(config_path)
    sources = _parse_sources(config)
    filters = _parse_filters(config)

    fetched_jobs = 0
    matched_jobs = 0
    created = 0
    updated = 0
    skipped = 0
    errors: list[str] = []

    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        for source in sources:
            try:
                jobs = _fetch_source_jobs(client, source)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{source.provider}:{source.company}: {exc}")
                continue

            fetched_jobs += len(jobs)
            for job in jobs:
                score = _score_job(job, filters)
                if not score["matched"]:
                    skipped += 1
                    continue
                matched_jobs += 1
                was_created = _upsert_scanned_job(db, job, score)
                if was_created:
                    created += 1
                else:
                    updated += 1

    db.flush()
    return JobScanResult(
        scanned_sources=len(sources),
        fetched_jobs=fetched_jobs,
        matched_jobs=matched_jobs,
        created=created,
        updated=updated,
        skipped=skipped,
        errors=errors,
    )


def _load_scan_config(config_path: str | None) -> dict[str, Any]:
    path = Path(config_path) if config_path else _default_config_path()
    if not path.exists():
        raise FileNotFoundError(f"Job source config not found: {path}")
    loaded = yaml.safe_load(path.read_text()) or {}
    if not isinstance(loaded, dict):
        raise ValueError("Job source config must be a mapping.")
    return loaded


def _default_config_path() -> Path:
    for parent in [Path.cwd(), *Path.cwd().parents]:
        candidate = parent / "config" / "job_sources.yml"
        if candidate.exists():
            return candidate
    return Path.cwd() / "config" / "job_sources.yml"


def _parse_sources(config: dict[str, Any]) -> list[SourceConfig]:
    raw_sources = config.get("sources") or []
    sources: list[SourceConfig] = []
    for raw in raw_sources:
        if not isinstance(raw, dict):
            continue
        provider = str(raw.get("provider") or "").strip().lower()
        company = str(raw.get("company") or "").strip()
        slug = str(raw.get("slug") or raw.get("token") or "").strip()
        if provider and company and slug:
            sources.append(SourceConfig(provider=provider, company=company, slug=slug))
    return sources


def _parse_filters(config: dict[str, Any]) -> FilterConfig:
    raw_filters = config.get("filters") if isinstance(config.get("filters"), dict) else {}
    raw_profiles = config.get("semantic_profiles") if isinstance(config.get("semantic_profiles"), dict) else {}

    profiles: dict[str, list[str]] = {}
    profile_labels: dict[str, str] = {}
    for key, raw in raw_profiles.items():
        if isinstance(raw, dict):
            terms = [str(term).lower() for term in raw.get("terms", [])]
            profiles[str(key)] = terms
            profile_labels[str(key)] = str(raw.get("label") or key).strip()

    return FilterConfig(
        positive=[str(term).lower() for term in raw_filters.get("positive", [])],
        negative=[str(term).lower() for term in raw_filters.get("negative", [])],
        locations=[str(term).lower() for term in raw_filters.get("locations", [])],
        semantic_profiles=profiles,
        semantic_labels=profile_labels,
    )


def _fetch_source_jobs(client: httpx.Client, source: SourceConfig) -> list[ScannedJob]:
    if source.provider == "ashby":
        return _fetch_ashby_jobs(client, source)
    if source.provider == "greenhouse":
        return _fetch_greenhouse_jobs(client, source)
    if source.provider == "lever":
        return _fetch_lever_jobs(client, source)
    raise ValueError(f"Unsupported provider: {source.provider}")


def _fetch_ashby_jobs(client: httpx.Client, source: SourceConfig) -> list[ScannedJob]:
    response = client.get(
        f"https://api.ashbyhq.com/posting-api/job-board/{source.slug}",
        params={"includeCompensation": "true"},
    )
    response.raise_for_status()
    payload = response.json()
    jobs = payload.get("jobs") if isinstance(payload, dict) else []
    results: list[ScannedJob] = []
    for item in jobs or []:
        if not isinstance(item, dict):
            continue
        title = _clean(item.get("title"))
        if not title:
            continue
        description = _html_to_text(
            item.get("descriptionHtml")
            or item.get("description")
            or item.get("jobDescriptionHtml")
            or ""
        )
        url = _clean(item.get("jobUrl") or item.get("hostedUrl") or item.get("externalLink"))
        if not url:
            job_id = _clean(item.get("id"))
            url = f"https://jobs.ashbyhq.com/{source.slug}/{job_id}" if job_id else f"https://jobs.ashbyhq.com/{source.slug}"
        results.append(
            ScannedJob(
                provider="ashby",
                company=source.company,
                title=title,
                location=_clean(item.get("location")),
                source_url=url,
                description=description,
                department=_clean(item.get("department") or item.get("team")),
                posted_at_raw=_clean(item.get("publishedDate") or item.get("createdAt")),
                metadata={"source_id": item.get("id"), "team": item.get("team")},
            )
        )
    return results


def _fetch_greenhouse_jobs(client: httpx.Client, source: SourceConfig) -> list[ScannedJob]:
    response = client.get(
        f"https://boards-api.greenhouse.io/v1/boards/{source.slug}/jobs",
        params={"content": "true"},
    )
    response.raise_for_status()
    payload = response.json()
    jobs = payload.get("jobs") if isinstance(payload, dict) else []
    results: list[ScannedJob] = []
    for item in jobs or []:
        if not isinstance(item, dict):
            continue
        title = _clean(item.get("title"))
        url = _clean(item.get("absolute_url"))
        if not title or not url:
            continue
        location = item.get("location") if isinstance(item.get("location"), dict) else {}
        departments = item.get("departments") if isinstance(item.get("departments"), list) else []
        department = _clean(departments[0].get("name")) if departments and isinstance(departments[0], dict) else None
        results.append(
            ScannedJob(
                provider="greenhouse",
                company=source.company,
                title=title,
                location=_clean(location.get("name") if isinstance(location, dict) else None),
                source_url=url,
                description=_html_to_text(item.get("content") or ""),
                department=department,
                posted_at_raw=_clean(item.get("updated_at")),
                metadata={"source_id": item.get("id"), "requisition_id": item.get("requisition_id")},
            )
        )
    return results


def _fetch_lever_jobs(client: httpx.Client, source: SourceConfig) -> list[ScannedJob]:
    response = client.get(f"https://api.lever.co/v0/postings/{source.slug}", params={"mode": "json"})
    response.raise_for_status()
    payload = response.json()
    jobs = payload if isinstance(payload, list) else []
    results: list[ScannedJob] = []
    for item in jobs:
        if not isinstance(item, dict):
            continue
        title = _clean(item.get("text"))
        url = _clean(item.get("hostedUrl") or item.get("applyUrl"))
        if not title or not url:
            continue
        categories = item.get("categories") if isinstance(item.get("categories"), dict) else {}
        lists = item.get("lists") if isinstance(item.get("lists"), list) else []
        description_parts = [_clean(item.get("descriptionPlain") or item.get("description")) or ""]
        for section in lists:
            if not isinstance(section, dict):
                continue
            description_parts.append(_clean(section.get("text")) or "")
            description_parts.append(_html_to_text(section.get("content") or ""))
        results.append(
            ScannedJob(
                provider="lever",
                company=source.company,
                title=title,
                location=_clean(categories.get("location")),
                source_url=url,
                description="\n".join(part for part in description_parts if part),
                department=_clean(categories.get("team") or categories.get("department")),
                posted_at_raw=str(item.get("createdAt")) if item.get("createdAt") else None,
                metadata={"source_id": item.get("id"), "commitment": categories.get("commitment")},
            )
        )
    return results


def _score_job(job: ScannedJob, filters: FilterConfig) -> dict[str, object]:
    text = _job_text(job)
    negative_matches = _matches_terms(text, filters.negative)
    positive_matches = _matches_terms(text, filters.positive)
    location_matches = _matches_terms((job.location or "").lower(), filters.locations)

    profile_scores: dict[str, int] = {}
    for profile, terms in filters.semantic_profiles.items():
        profile_scores[profile] = len(_matches_terms(text, terms))
    best_profile = max(profile_scores, key=profile_scores.get) if profile_scores else None
    best_profile_score = profile_scores.get(best_profile, 0) if best_profile else 0

    score = (len(positive_matches) * 8) + (len(location_matches) * 4) + (best_profile_score * 10)
    if negative_matches:
        score -= 40 + (len(negative_matches) * 10)

    title_text = job.title.lower()
    title_match = bool(
        _matches_terms(
            title_text,
            [
            "ai",
            "llm",
            "machine learning",
            "product manager",
            "product lead",
            "platform engineer",
            "solutions engineer",
            "forward deployed",
            ],
        )
    )
    matched = (
        score >= 28
        and not negative_matches
        and (len(positive_matches) >= 2 or best_profile_score >= 2 or title_match)
    )
    return {
        "matched": matched,
        "score": score,
        "positive_matches": positive_matches,
        "negative_matches": negative_matches,
        "location_matches": location_matches,
        "role_family": best_profile,
        "role_family_label": filters.semantic_labels.get(best_profile or "", best_profile or "General"),
        "industry_tags": _industry_tags(text),
        "content_hash": _content_hash(job),
        "semantic_summary": _semantic_summary(job, positive_matches, best_profile),
    }


def _upsert_scanned_job(db: Session, job: ScannedJob, score: dict[str, object]) -> bool:
    existing = db.scalar(select(Opportunity).where(Opportunity.normalized_url == job.source_url))
    created = existing is None
    opportunity = existing or Opportunity(
        title=job.title,
        company_name=job.company,
        location=job.location,
        work_mode=_infer_work_mode(job.location, job.description),
        normalized_url=job.source_url,
        source_display_url=job.source_url,
        resolved_source_url=job.source_url,
        source_vendor=job.provider,
        source_validation_status=SourceValidationStatus.validated,
        source_http_status=200,
        source_checked_at=datetime.now(UTC),
        source_kind=OpportunitySourceKind.market_scan,
        workflow_status=OpportunityWorkflowStatus.reviewing,
    )
    if created:
        db.add(opportunity)
        db.flush()

    opportunity.title = job.title
    opportunity.company_name = job.company
    opportunity.location = job.location
    opportunity.work_mode = _infer_work_mode(job.location, job.description)
    opportunity.normalized_url = job.source_url
    opportunity.source_display_url = job.source_url
    opportunity.resolved_source_url = job.source_url
    opportunity.source_vendor = job.provider
    opportunity.source_validation_status = SourceValidationStatus.validated
    opportunity.source_http_status = 200
    opportunity.source_checked_at = datetime.now(UTC)
    opportunity.source_error = None
    opportunity.source_kind = OpportunitySourceKind.market_scan
    opportunity.workflow_status = OpportunityWorkflowStatus.reviewing
    opportunity.why_fit_summary = str(score["semantic_summary"])

    if opportunity.application_record is None:
        opportunity.application_record = ApplicationRecord(
            opportunity_id=opportunity.id,
            status=ApplicationStatus.deciding,
            next_step="Review the JD and decide whether to run fit analysis.",
            contact_log=[],
        )

    raw_metadata = {
        **job.metadata,
        "department": job.department,
        "posted_at_raw": job.posted_at_raw,
        "scan_score": score["score"],
        "content_hash": score["content_hash"],
        "positive_matches": score["positive_matches"],
        "location_matches": score["location_matches"],
        "role_family": score["role_family"],
        "role_family_label": score["role_family_label"],
        "industry_tags": score["industry_tags"],
        "description_preview": job.description[:2000],
    }
    _upsert_scan_source(db, opportunity, job, raw_metadata)
    return created


def _upsert_scan_source(
    db: Session,
    opportunity: Opportunity,
    job: ScannedJob,
    raw_metadata: dict[str, object],
) -> None:
    existing = next(
        (
            source
            for source in opportunity.sources
            if source.origin_type == OpportunityOriginType.market_scan and source.source_url == job.source_url
        ),
        None,
    )
    if existing is None:
        opportunity.sources.append(
            OpportunitySource(
                opportunity_id=opportunity.id,
                origin_type=OpportunityOriginType.market_scan,
                source_url=job.source_url,
                source_label=job.company,
                vendor=job.provider,
                raw_metadata=raw_metadata,
            )
        )
    else:
        existing.source_label = job.company
        existing.vendor = job.provider
        existing.raw_metadata = raw_metadata
        db.add(existing)


def _job_text(job: ScannedJob) -> str:
    return " ".join(
        part
        for part in [
            job.company,
            job.title,
            job.location or "",
            job.department or "",
            job.description,
        ]
        if part
    ).lower()


def _matches_terms(text: str, terms: list[str]) -> list[str]:
    matches: list[str] = []
    for term in terms:
        if not term:
            continue
        escaped = re.escape(term)
        if re.search(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", text):
            matches.append(term)
    return matches


def _industry_tags(text: str) -> list[str]:
    tags: list[str] = []
    mapping = {
        "legal_ai": ["legal", "law", "contract"],
        "healthcare_ai": ["health", "clinical", "medical", "patient"],
        "fintech_ai": ["finance", "fintech", "banking", "payments", "risk"],
        "sales_ai": ["sales", "crm", "revenue", "gtm"],
        "support_ai": ["support", "contact center", "customer service"],
        "hr_ai": ["hr", "recruiting", "talent", "people ops"],
        "devtools_ai": ["developer", "devtool", "api", "infrastructure", "platform"],
    }
    for tag, terms in mapping.items():
        if any(term in text for term in terms):
            tags.append(tag)
    return tags


def _semantic_summary(job: ScannedJob, matches: list[str], role_family: str | None) -> str:
    parts = []
    if role_family:
        parts.append(f"Matched {role_family.replace('_', ' ')} profile.")
    if matches:
        parts.append(f"Signals: {', '.join(matches[:6])}.")
    if job.department:
        parts.append(f"Department: {job.department}.")
    return " ".join(parts) or "Matched the configured scan filters."


def _infer_work_mode(location: str | None, description: str) -> str:
    text = f"{location or ''} {description}".lower()
    if "remote" in text:
        return "remote"
    if "hybrid" in text:
        return "hybrid"
    if location:
        return "onsite"
    return "unknown"


def _content_hash(job: ScannedJob) -> str:
    payload = "\n".join([job.company, job.title, job.location or "", job.description])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _html_to_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return _clean(BeautifulSoup(value, "html.parser").get_text(" ", strip=True)) or ""


def _clean(value: object) -> str | None:
    if value is None:
        return None
    compact = re.sub(r"\s+", " ", str(value)).strip()
    return compact or None
