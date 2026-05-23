from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.config import get_settings
from app.models.link_analysis import FetchStrategy

settings = get_settings()

COMMON_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
}


@dataclass(frozen=True)
class EvidenceSnippet:
    kind: str
    label: str
    snippet: str
    confidence: float
    source_locator: str | None = None


@dataclass(frozen=True)
class ExtractedJobPosting:
    normalized_url: str
    vendor: str
    fetch_strategy: FetchStrategy
    title: str
    company: str
    location: str | None
    work_mode: str | None
    employment_type: str | None
    seniority: str | None
    compensation_text: str | None
    posted_at_raw: str | None
    jd_summary: str | None
    responsibilities: list[str]
    required_skills: list[str]
    preferred_skills: list[str]
    raw_text: str
    extraction_confidence: float
    evidence: list[EvidenceSnippet]


def detect_vendor(url: str, html: str = "") -> tuple[str, FetchStrategy]:
    host = urlparse(url).netloc.lower()
    body = html.lower()

    if "greenhouse" in host or "greenhouse.io" in host:
        return "greenhouse", FetchStrategy.ats_parser
    if "jobs.lever.co" in host or "lever.co" in host:
        return "lever", FetchStrategy.ats_parser
    if "ashbyhq.com" in host:
        return "ashby", FetchStrategy.ats_parser
    if "myworkdayjobs.com" in host or "workday" in body:
        return "workday", FetchStrategy.ats_parser
    return "generic", FetchStrategy.static_fetch


def _clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    compact = " ".join(value.split())
    return compact or None


def _domain_company_fallback(url: str) -> str:
    host = urlparse(url).netloc.lower()
    parts = [part for part in host.split(".") if part not in {"www", "jobs", "boards"}]
    if not parts:
        return "Unknown company"
    return parts[0].replace("-", " ").title()


def _meta_content(soup: BeautifulSoup, *, property_name: str | None = None, name: str | None = None) -> str | None:
    if property_name:
        tag = soup.select_one(f'meta[property=\"{property_name}\"]')
    elif name:
        tag = soup.select_one(f'meta[name=\"{name}\"]')
    else:
        tag = None
    if tag is None:
        return None
    content = tag.get("content")
    return _clean_text(content if isinstance(content, str) else None)


def _title_company_from_document_title(title_text: str | None) -> tuple[str | None, str | None]:
    cleaned = _clean_text(title_text)
    if not cleaned:
        return None, None

    job_application_match = re.match(r"Job Application for (.+?) at (.+)", cleaned, re.IGNORECASE)
    if job_application_match:
        return (
            _clean_text(job_application_match.group(1)),
            _clean_text(job_application_match.group(2)),
        )

    jobs_at_match = re.match(r"Jobs at (.+)", cleaned, re.IGNORECASE)
    if jobs_at_match:
        return None, _clean_text(jobs_at_match.group(1))

    return None, None


def _company_from_branding(soup: BeautifulSoup) -> str | None:
    logo = soup.select_one(".logo img, header img, img[alt*='Logo']")
    if logo is None:
        return None

    alt = logo.get("alt")
    if not isinstance(alt, str):
        return None

    compact = _clean_text(alt.replace(" Logo", "").replace(" logo", ""))
    return compact


def _location_from_dom(soup: BeautifulSoup) -> str | None:
    selectors = [
        ".job__location",
        "[data-testid*='location']",
        ".posting-categories .location",
        ".job-location",
        ".location",
    ]
    for selector in selectors:
        node = soup.select_one(selector)
        if node is None:
            continue
        value = _clean_text(node.get_text(" ", strip=True))
        if value and len(value) <= 160:
            return value
    return None


def _text_blocks(soup: BeautifulSoup) -> list[str]:
    blocks: list[str] = []
    for node in soup.find_all(["p", "li"]):
        text = _clean_text(node.get_text(" ", strip=True))
        if text and len(text) > 30:
            blocks.append(text)
    return blocks


def _unique_preserving_order(values: list[str], limit: int) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for value in values:
        compact = " ".join(value.split())
        if not compact or compact in seen:
            continue
        seen.add(compact)
        unique.append(compact)
        if len(unique) >= limit:
            break
    return unique


def _extract_lists(soup: BeautifulSoup) -> tuple[list[str], list[str], list[str]]:
    responsibilities: list[str] = []
    required_skills: list[str] = []
    preferred_skills: list[str] = []

    for heading in soup.find_all(["h2", "h3", "h4", "strong", "b"]):
        heading_text = (heading.get_text(" ", strip=True) or "").lower()
        sibling = heading.find_next(["ul", "ol"])
        if sibling is None:
            continue

        candidate_items = [
            item
            for item in (_clean_text(li.get_text(" ", strip=True)) for li in sibling.find_all("li"))
            if item
        ]
        if not candidate_items:
            continue

        if any(token in heading_text for token in {"responsibil", "what you will do", "what you'll do"}):
            responsibilities.extend(candidate_items)
        elif any(token in heading_text for token in {"require", "qualification", "must have"}):
            required_skills.extend(candidate_items)
        elif any(token in heading_text for token in {"preferred", "nice to have", "bonus"}):
            preferred_skills.extend(candidate_items)

    return (
        _unique_preserving_order(responsibilities, 10),
        _unique_preserving_order(required_skills, 10),
        _unique_preserving_order(preferred_skills, 10),
    )


def _find_field_from_keywords(text_blocks: list[str], keywords: set[str]) -> str | None:
    for block in text_blocks:
        lower = block.lower()
        if any(keyword in lower for keyword in keywords):
            return block
    return None


def _description_blocks(raw_text: str) -> list[str]:
    blocks = [_clean_text(part) for part in re.split(r"\n\s*\n", raw_text)]
    return [block for block in blocks if block]


def _extract_lists_from_text(raw_text: str) -> tuple[list[str], list[str], list[str]]:
    responsibilities: list[str] = []
    required_skills: list[str] = []
    preferred_skills: list[str] = []

    current: str | None = None
    for raw_line in raw_text.splitlines():
        line = _clean_text(raw_line.strip())
        if not line:
            current = None
            continue

        normalized = line.lower().rstrip(":")
        if any(token in normalized for token in {"responsibil", "what you will do", "what you'll do"}):
            current = "responsibilities"
            continue
        if any(token in normalized for token in {"requirements", "qualifications", "must have", "minimum qualifications"}):
            current = "required"
            continue
        if any(token in normalized for token in {"preferred", "nice to have", "bonus", "good to have"}):
            current = "preferred"
            continue

        bullet = raw_line.lstrip().startswith(("-", "*", "•"))
        if current is None and not bullet:
            continue

        item = line.lstrip("-*• ").strip()
        if not item:
            continue

        if current == "responsibilities":
            responsibilities.append(item)
        elif current == "required":
            required_skills.append(item)
        elif current == "preferred":
            preferred_skills.append(item)
        elif bullet:
            responsibilities.append(item)

    return (
        _unique_preserving_order(responsibilities, 10),
        _unique_preserving_order(required_skills, 10),
        _unique_preserving_order(preferred_skills, 10),
    )


def _field_from_label(raw_text: str, labels: tuple[str, ...]) -> str | None:
    for raw_line in raw_text.splitlines():
        line = _clean_text(raw_line)
        if not line:
            continue
        lower = line.lower()
        for label in labels:
            prefix = f"{label.lower()}:"
            if lower.startswith(prefix):
                return _clean_text(line[len(prefix) :].strip())
    return None


def _infer_work_mode(location: str | None, raw_text: str) -> str | None:
    combined = " ".join(filter(None, [location, raw_text])).lower()
    if "hybrid" in combined:
        return "hybrid"
    if "remote" in combined or "work from home" in combined:
        return "remote"
    if "onsite" in combined or "on-site" in combined or "in office" in combined:
        return "onsite"
    return None


def _infer_seniority(title: str) -> str | None:
    title_lower = title.lower()
    if any(token in title_lower for token in {"principal", "distinguished"}):
        return "principal"
    if any(token in title_lower for token in {"staff", "senior", "sr."}):
        return "senior"
    if "lead" in title_lower:
        return "lead"
    if any(token in title_lower for token in {"intern", "apprentice"}):
        return "intern"
    return "mid"


def _estimate_confidence(
    title: str | None,
    company: str | None,
    raw_text: str,
    responsibilities: list[str],
    required_skills: list[str],
    structured_fields: int = 0,
) -> float:
    score = 0.15
    if title:
        score += 0.18
    if company:
        score += 0.12
    if len(raw_text) > 1200:
        score += 0.18
    if responsibilities:
        score += 0.1
    if required_skills:
        score += 0.1
    if len(raw_text) > 3000:
        score += 0.08
    score += min(structured_fields * 0.05, 0.22)
    return min(score, 0.96)


def _flatten_json_ld(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        items = [value]
        graph = value.get("@graph")
        if isinstance(graph, list):
            items.extend(item for item in graph if isinstance(item, dict))
        return items
    if isinstance(value, list):
        flattened: list[dict[str, Any]] = []
        for item in value:
            flattened.extend(_flatten_json_ld(item))
        return flattened
    return []


def _structured_job_posting(soup: BeautifulSoup) -> dict[str, Any] | None:
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = script.string or script.get_text(strip=True)
        if not raw:
            continue
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        for item in _flatten_json_ld(parsed):
            item_type = item.get("@type")
            if item_type == "JobPosting" or (
                isinstance(item_type, list) and "JobPosting" in item_type
            ):
                return item
    return None


def _job_location_from_structured(job_posting: dict[str, Any]) -> str | None:
    job_location = job_posting.get("jobLocation")
    candidates = job_location if isinstance(job_location, list) else [job_location]
    labels: list[str] = []

    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        raw_address = candidate.get("address")
        address: dict[str, Any] = raw_address if isinstance(raw_address, dict) else {}
        locality = address.get("addressLocality")
        region = address.get("addressRegion")
        country = address.get("addressCountry")
        parts = [
            _clean_text(str(locality)) if locality is not None else None,
            _clean_text(str(region)) if region is not None else None,
            _clean_text(str(country)) if country is not None else None,
        ]
        label = ", ".join(part for part in parts if part)
        if label:
            labels.append(label)

    return " | ".join(_unique_preserving_order(labels, 3)) or None


def _salary_text(job_posting: dict[str, Any]) -> str | None:
    base_salary = job_posting.get("baseSalary")
    if not isinstance(base_salary, dict):
        return None
    currency = base_salary.get("currency")
    value = base_salary.get("value")
    if isinstance(value, dict):
        minimum = value.get("minValue")
        maximum = value.get("maxValue")
        unit = value.get("unitText")
        if minimum is not None or maximum is not None:
            return _clean_text(f"{currency or ''} {minimum or '?'} - {maximum or '?'} {unit or ''}")
    return _clean_text(str(base_salary))


def _extract_from_structured_data(
    url: str,
    html: str,
    vendor: str,
    strategy: FetchStrategy,
) -> ExtractedJobPosting | None:
    soup = BeautifulSoup(html, "html.parser")
    job_posting = _structured_job_posting(soup)
    if job_posting is None:
        return None

    description_html = str(job_posting.get("description") or "")
    description_soup = BeautifulSoup(description_html, "html.parser")
    description_text = _clean_text(description_soup.get_text(" ", strip=True)) or ""
    page_blocks = _text_blocks(soup)
    responsibilities, required_skills, preferred_skills = _extract_lists(description_soup)
    if not responsibilities and not required_skills and not preferred_skills:
        responsibilities, required_skills, preferred_skills = _extract_lists(soup)

    title = _clean_text(str(job_posting.get("title") or "")) or "Untitled role"
    hiring_org = job_posting.get("hiringOrganization")
    company = (
        _clean_text(str(hiring_org.get("name")))
        if isinstance(hiring_org, dict) and hiring_org.get("name")
        else None
    ) or _meta_content(soup, property_name="og:site_name") or _domain_company_fallback(url)
    location = _job_location_from_structured(job_posting) or _find_field_from_keywords(
        page_blocks[:12], {"bangalore", "bengaluru", "mumbai", "remote", "hybrid"}
    )
    work_mode = _infer_work_mode(location, description_text)
    employment_type = _clean_text(str(job_posting.get("employmentType"))) if job_posting.get("employmentType") else None
    posted_at_raw = _clean_text(str(job_posting.get("datePosted"))) if job_posting.get("datePosted") else None
    compensation_text = _salary_text(job_posting) or _find_field_from_keywords(
        page_blocks[:20], {"lpa", "salary", "compensation", "ctc"}
    )
    summary = page_blocks[0] if page_blocks else (description_text[:280] if description_text else None)
    raw_text = description_text or "\n".join(page_blocks)

    structured_fields = sum(
        1
        for value in [title, company, location, employment_type, posted_at_raw, compensation_text]
        if value
    )
    confidence = _estimate_confidence(
        title,
        company,
        raw_text,
        responsibilities,
        required_skills,
        structured_fields,
    )

    evidence = [
        EvidenceSnippet("structured", "Structured title", title, 0.92, "json-ld:title"),
        EvidenceSnippet("structured", "Structured company", company, 0.88, "json-ld:hiringOrganization"),
    ]
    if location:
        evidence.append(EvidenceSnippet("structured", "Structured location", location, 0.84, "json-ld:jobLocation"))
    if summary:
        evidence.append(EvidenceSnippet("summary", "Job summary", summary, 0.72, "json-ld:description"))

    return ExtractedJobPosting(
        normalized_url=url,
        vendor=vendor,
        fetch_strategy=strategy,
        title=title,
        company=company,
        location=location,
        work_mode=work_mode,
        employment_type=employment_type,
        seniority=_infer_seniority(title),
        compensation_text=compensation_text,
        posted_at_raw=posted_at_raw,
        jd_summary=summary,
        responsibilities=responsibilities,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        raw_text=raw_text,
        extraction_confidence=confidence,
        evidence=evidence,
    )


def _generic_extract(url: str, html: str, vendor: str, strategy: FetchStrategy) -> ExtractedJobPosting:
    soup = BeautifulSoup(html, "html.parser")
    document_title = soup.title.get_text(" ", strip=True) if soup.title else None
    parsed_title, parsed_company = _title_company_from_document_title(document_title)
    title_tag = soup.find("h1")
    title = (
        _clean_text(title_tag.get_text(" ", strip=True) if title_tag else None)
        or _meta_content(soup, property_name="og:title")
        or parsed_title
        or "Untitled role"
    )
    company = (
        parsed_company
        or _company_from_branding(soup)
        or _meta_content(soup, property_name="og:site_name")
        or _meta_content(soup, name="twitter:site")
        or _domain_company_fallback(url)
    )
    text_blocks = _text_blocks(soup)
    raw_text = "\n".join(text_blocks)
    responsibilities, required_skills, preferred_skills = _extract_lists(soup)

    location = (
        _location_from_dom(soup)
        or _meta_content(soup, property_name="og:description")
        or _find_field_from_keywords(text_blocks[:12], {"bangalore", "bengaluru", "mumbai", "remote", "hybrid"})
    )
    compensation_text = _find_field_from_keywords(text_blocks[:20], {"lpa", "salary", "compensation", "ctc"})
    work_mode = _infer_work_mode(location, raw_text)
    summary = text_blocks[0] if text_blocks else None
    confidence = _estimate_confidence(title, company, raw_text, responsibilities, required_skills)

    evidence = [
        EvidenceSnippet("field", "Role title", title, min(confidence, 0.95), "h1"),
        EvidenceSnippet("field", "Company", company, 0.7, "document-title-or-branding"),
    ]
    if location:
        evidence.append(EvidenceSnippet("field", "Location signal", location, 0.58, "body"))
    if summary:
        evidence.append(EvidenceSnippet("summary", "Job summary", summary, 0.62, "body"))

    return ExtractedJobPosting(
        normalized_url=url,
        vendor=vendor,
        fetch_strategy=strategy,
        title=title,
        company=company,
        location=location,
        work_mode=work_mode,
        employment_type=None,
        seniority=_infer_seniority(title),
        compensation_text=compensation_text,
        posted_at_raw=None,
        jd_summary=summary,
        responsibilities=responsibilities,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        raw_text=raw_text,
        extraction_confidence=confidence,
        evidence=evidence,
    )


def _extract_with_browser(url: str) -> str | None:
    if not settings.playwright_fallback_enabled:
        return None

    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return None

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, wait_until="networkidle", timeout=30000)
            html = page.content()
            browser.close()
            return html
    except Exception:
        return None


def fetch_and_extract_job(url: str) -> ExtractedJobPosting:
    with httpx.Client(follow_redirects=True, timeout=30.0, headers=COMMON_HEADERS) as client:
        response = client.get(url)
        response.raise_for_status()
        html = response.text
        normalized_url = str(response.url)

    vendor, strategy = detect_vendor(normalized_url, html)
    extracted = _extract_from_structured_data(normalized_url, html, vendor, strategy)
    if extracted is None:
        extracted = _generic_extract(normalized_url, html, vendor, strategy)

    if extracted.extraction_confidence < 0.45 or len(extracted.raw_text) < 800:
        browser_html = _extract_with_browser(normalized_url)
        if browser_html:
            extracted = _extract_from_structured_data(
                normalized_url,
                browser_html,
                vendor,
                FetchStrategy.browser_fallback,
            ) or _generic_extract(
                normalized_url,
                browser_html,
                vendor,
                FetchStrategy.browser_fallback,
            )

    return extracted


def _context_snippet(text: str, keyword: str) -> str:
    start = max(text.find(keyword) - 48, 0)
    end = min(start + len(keyword) + 96, len(text))
    return _clean_text(text[start:end]) or keyword


def build_manual_job_posting(
    *,
    title: str,
    company: str,
    job_description: str,
    location: str | None = None,
    work_mode: str | None = None,
    compensation_text: str | None = None,
    source_url: str | None = None,
) -> ExtractedJobPosting:
    cleaned_title = _clean_text(title) or "Untitled role"
    cleaned_company = _clean_text(company) or "Unknown company"
    raw_text = job_description.strip()
    blocks = _description_blocks(raw_text)
    responsibilities, required_skills, preferred_skills = _extract_lists_from_text(raw_text)

    derived_location = (
        _clean_text(location)
        or _field_from_label(raw_text, ("location",))
        or _find_field_from_keywords(
            blocks[:12],
            {"bangalore", "bengaluru", "mumbai", "remote", "hybrid", "san francisco", "new york"},
        )
    )
    derived_compensation = (
        _clean_text(compensation_text)
        or _field_from_label(raw_text, ("compensation", "salary", "ctc"))
        or _find_field_from_keywords(blocks[:20], {"lpa", "salary", "compensation", "ctc", "usd"})
    )
    summary = blocks[0] if blocks else _clean_text(raw_text[:280])
    derived_work_mode = _clean_text(work_mode) or _infer_work_mode(derived_location, raw_text)
    confidence = _estimate_confidence(
        cleaned_title,
        cleaned_company,
        raw_text,
        responsibilities,
        required_skills,
        structured_fields=sum(
            1 for value in [cleaned_title, cleaned_company, derived_location, derived_compensation] if value
        ),
    )

    evidence = [
        EvidenceSnippet("manual", "Pasted title", cleaned_title, 0.98, "manual:title"),
        EvidenceSnippet("manual", "Pasted company", cleaned_company, 0.98, "manual:company"),
        EvidenceSnippet(
            "manual",
            "Pasted description",
            summary or raw_text[:220],
            0.94,
            "manual:job_description",
        ),
    ]
    if derived_location:
        evidence.append(
            EvidenceSnippet("manual", "Location", derived_location, 0.88, "manual:location")
        )
    if source_url:
        evidence.append(EvidenceSnippet("manual", "Source URL", source_url, 0.7, "manual:source_url"))

    return ExtractedJobPosting(
        normalized_url=source_url or "",
        vendor="manual",
        fetch_strategy=FetchStrategy.static_fetch,
        title=cleaned_title,
        company=cleaned_company,
        location=derived_location,
        work_mode=derived_work_mode,
        employment_type=None,
        seniority=_infer_seniority(cleaned_title),
        compensation_text=derived_compensation,
        posted_at_raw=None,
        jd_summary=summary,
        responsibilities=responsibilities,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        raw_text=raw_text,
        extraction_confidence=confidence,
        evidence=evidence,
    )


def heuristic_risks_from_posting(posting: ExtractedJobPosting) -> tuple[list[str], list[EvidenceSnippet]]:
    raw_text = posting.raw_text.lower()
    risks: list[str] = []
    evidence: list[EvidenceSnippet] = []
    risk_keywords: dict[str, set[str]] = {
        "Night meetings or regular timezone overlap": {
            "us overlap",
            "night shift",
            "global overlap",
            "late evening",
            "overlap with us",
            "overlap with eu",
            "pst",
            "est",
        },
        "Client-facing or forward-deployed expectations": {
            "client-facing",
            "client facing",
            "forward deployed",
            "customer account",
            "technical spoc",
            "available when clients are",
            "customer-facing",
            "pre-sales",
            "pre sales",
        },
        "Support-heavy maintenance role": {
            "production support",
            "ticket queue",
            "maintenance",
            "on-call",
            "on call",
            "weekend support",
            "incident response",
            "support rotation",
        },
    }

    for label, keywords in risk_keywords.items():
        for keyword in keywords:
            if keyword in raw_text:
                risks.append(label)
                evidence.append(
                    EvidenceSnippet(
                        "heuristic",
                        label,
                        _context_snippet(raw_text, keyword),
                        0.82,
                        "raw_text",
                    )
                )
                break

    return risks, evidence
