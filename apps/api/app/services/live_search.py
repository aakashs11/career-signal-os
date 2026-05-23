from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote_plus

import httpx

from app.core.config import get_settings

OFFICIAL_PORTALS = [
    {
        "country": "Europe-wide",
        "source": "EURES",
        "url": "https://eures.europa.eu/jobs_en",
        "coverage": "Cross-country EU job mobility portal.",
    },
    {
        "country": "Germany",
        "source": "Make it in Germany",
        "url": "https://www.make-it-in-germany.com/en/working-in-germany/job-listings",
        "coverage": "International skilled-worker jobs and Germany guidance.",
    },
    {
        "country": "Germany",
        "source": "Federal Employment Agency",
        "url": "https://www.arbeitsagentur.de/jobsuche/",
        "coverage": "Official German job search.",
    },
    {
        "country": "Norway",
        "source": "Arbeidsplassen",
        "url": "https://arbeidsplassen.nav.no/stillinger",
        "coverage": "Official NAV job vacancies.",
    },
    {
        "country": "Sweden",
        "source": "Platsbanken",
        "url": "https://arbetsformedlingen.se/platsbanken/",
        "coverage": "Official Swedish public job bank.",
    },
    {
        "country": "Denmark",
        "source": "Workindenmark",
        "url": "https://www.workindenmark.dk/Find-a-job",
        "coverage": "Official Danish international recruitment portal.",
    },
    {
        "country": "Finland",
        "source": "Job Market Finland",
        "url": "https://tyomarkkinatori.fi/en/personal-customers/vacancies",
        "coverage": "Official Finnish vacancies.",
    },
    {
        "country": "France",
        "source": "France Travail",
        "url": "https://candidat.francetravail.fr/offres/recherche",
        "coverage": "Official French job search.",
    },
    {
        "country": "Netherlands",
        "source": "werk.nl",
        "url": "https://www.werk.nl/werkzoekenden/vacatures/",
        "coverage": "Official Dutch UWV job portal.",
    },
    {
        "country": "United Kingdom",
        "source": "Find a job",
        "url": "https://www.gov.uk/find-a-job",
        "coverage": "Official UK government job search.",
    },
    {
        "country": "Ireland",
        "source": "JobsIreland",
        "url": "https://jobsireland.ie/",
        "coverage": "Official Irish public employment job board.",
    },
    {
        "country": "Switzerland",
        "source": "Job-Room",
        "url": "https://www.job-room.ch/",
        "coverage": "Official Swiss public employment portal.",
    },
    {
        "country": "Austria",
        "source": "AMS eJob-Room",
        "url": "https://jobs.ams.at/public/emps/",
        "coverage": "Official Austrian employment service portal.",
    },
    {
        "country": "Spain",
        "source": "Empleate",
        "url": "https://www.empleate.gob.es/empleo/",
        "coverage": "Official Spanish employment portal.",
    },
    {
        "country": "Portugal",
        "source": "IEFP",
        "url": "https://iefponline.iefp.pt/IEFP/pesquisas/search.do",
        "coverage": "Official Portuguese employment portal.",
    },
    {
        "country": "Italy",
        "source": "Cliclavoro",
        "url": "https://www.cliclavoro.gov.it/",
        "coverage": "Official Italian work and employment portal.",
    },
    {
        "country": "Poland",
        "source": "Praca.gov.pl",
        "url": "https://oferty.praca.gov.pl/portal/index.cbop",
        "coverage": "Official Polish central job offer database.",
    },
    {
        "country": "Estonia",
        "source": "Tootukassa",
        "url": "https://www.tootukassa.ee/en/jobs",
        "coverage": "Official Estonian unemployment insurance fund jobs.",
    },
    {
        "country": "India",
        "source": "National Career Service",
        "url": "https://www.ncs.gov.in/job-seeker/Pages/Search.aspx",
        "coverage": "Official Indian national career service job search.",
    },
]

COUNTRY_ALIASES = {
    "mumbai": "india",
    "bangalore": "india",
    "bengaluru": "india",
    "delhi": "india",
    "gurgaon": "india",
    "gurugram": "india",
    "hyderabad": "india",
    "pune": "india",
    "berlin": "germany",
    "munich": "germany",
    "hamburg": "germany",
    "oslo": "norway",
    "bergen": "norway",
    "stockholm": "sweden",
    "gothenburg": "sweden",
    "copenhagen": "denmark",
    "helsinki": "finland",
    "paris": "france",
    "amsterdam": "netherlands",
    "london": "united kingdom",
    "dublin": "ireland",
    "zurich": "switzerland",
    "vienna": "austria",
    "madrid": "spain",
    "lisbon": "portugal",
    "milan": "italy",
    "warsaw": "poland",
    "tallinn": "estonia",
}

REDDIT_COMMUNITIES = [
    "careerguidance",
    "jobs",
    "productmanagement",
    "ProductManagement",
    "startups",
    "SaaS",
    "MachineLearning",
    "LocalLLaMA",
    "ExperiencedDevs",
    "cscareerquestionsEU",
    "developerIndia",
    "Bangalore",
    "mumbai",
    "berlin",
    "germany",
    "Norway",
    "cscareerquestions",
    "ArtificialInteligence",
    "singularity",
    "developersIndia",
    "IndiaTech",
    "indianstartups",
    "EUjobs",
    "Netherlands",
    "copenhagen",
    "Stockholm",
    "Finland",
    "france",
    "london",
    "Ireland",
]


@dataclass(frozen=True)
class LiveSearchQuery:
    query: str
    location: str | None = None
    country: str | None = None
    remote: bool = False
    max_results: int = 20


def run_live_search(payload: LiveSearchQuery) -> dict[str, Any]:
    normalized_query = " ".join(payload.query.split())
    normalized_location = " ".join((payload.location or "").split())
    now = datetime.now(UTC).isoformat()

    jobs, job_status = _search_google_jobs(
        query=normalized_query,
        location=normalized_location,
        remote=payload.remote,
        max_results=payload.max_results,
    )
    reddit_posts, reddit_status = _search_reddit_signals(
        query=normalized_query,
        location=normalized_location,
    )

    return {
        "searched_at": now,
        "job_results": jobs,
        "source_status": [job_status, reddit_status],
        "official_portals": _official_portal_links(normalized_query, normalized_location, payload.country),
        "reddit_signals": reddit_posts,
        "news_signals": _news_signal_links(normalized_query, normalized_location),
        "source_links": _source_discovery_links(normalized_query, normalized_location),
    }


def _search_google_jobs(
    *,
    query: str,
    location: str,
    remote: bool,
    max_results: int = 20,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    settings = get_settings()
    if not settings.serpapi_api_key:
        return [], {
            "source": "Google Jobs via SerpAPI",
            "status": "not_configured",
            "message": "SERPAPI_API_KEY is not configured.",
        }

    search_query = f"{query} jobs"
    if remote:
        search_query = f"{search_query} remote"
    if location:
        search_query = f"{search_query} {location}"

    results = []
    next_page_token: str | None = None
    request_count = 0
    requested_results = min(max(max_results, 1), 50)

    try:
        with httpx.Client(timeout=20.0) as client:
            while len(results) < requested_results and request_count < 5:
                params = {
                    "engine": "google_jobs",
                    "q": search_query,
                    "location": location or None,
                    "api_key": settings.serpapi_api_key,
                }
                if next_page_token:
                    params["next_page_token"] = next_page_token

                response = client.get("https://serpapi.com/search.json", params=params)
                response.raise_for_status()
                payload = response.json()
                request_count += 1

                for item in payload.get("jobs_results", []):
                    if len(results) >= requested_results:
                        break
                    if not isinstance(item, dict):
                        continue
                    apply_options = item.get("apply_options") if isinstance(item.get("apply_options"), list) else []
                    apply_url = None
                    if apply_options and isinstance(apply_options[0], dict):
                        apply_url = apply_options[0].get("link")

                    results.append(
                        {
                            "title": str(item.get("title") or "Untitled role"),
                            "company": str(item.get("company_name") or "Unknown company"),
                            "location": str(item.get("location") or location or "Unknown location"),
                            "source": str(item.get("via") or "Google Jobs"),
                            "url": str(apply_url or item.get("share_link") or ""),
                            "posted_at": str((item.get("detected_extensions") or {}).get("posted_at") or ""),
                            "description": str(item.get("description") or "")[:900],
                        }
                    )

                pagination = payload.get("serpapi_pagination") if isinstance(payload, dict) else {}
                next_page_token = (
                    pagination.get("next_page_token") if isinstance(pagination, dict) else None
                )
                if not next_page_token:
                    break
    except Exception as exc:  # noqa: BLE001
        return [], {
            "source": "Google Jobs via SerpAPI",
            "status": "failed",
            "message": str(exc),
        }

    return results, {
        "source": "Google Jobs via SerpAPI",
        "status": "ok",
        "message": f"{len(results)} results returned across {request_count} SerpAPI request(s).",
    }


def _search_reddit_signals(*, query: str, location: str) -> tuple[list[dict[str, Any]], dict[str, str]]:
    search_terms = " ".join(
        part
        for part in [
            query,
            location,
            "(hiring OR startup OR funding OR careers OR referral OR opening)",
        ]
        if part
    )
    params = {
        "q": search_terms,
        "sort": "new",
        "t": "month",
        "limit": "12",
        "type": "link",
    }
    headers = {"User-Agent": "Career Signal OS local career research/0.1"}

    try:
        with httpx.Client(timeout=12.0, headers=headers, follow_redirects=True) as client:
            response = client.get("https://www.reddit.com/search.json", params=params)
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:  # noqa: BLE001
        return [], {
            "source": "Reddit",
            "status": "link_only",
            "message": f"Reddit fetch failed or was blocked: {exc}. Use the Reddit links instead.",
        }

    children = (payload.get("data") or {}).get("children") or []
    posts: list[dict[str, Any]] = []
    for child in children:
        data = child.get("data") if isinstance(child, dict) else None
        if not isinstance(data, dict):
            continue
        posts.append(
            {
                "title": str(data.get("title") or "Untitled Reddit post"),
                "subreddit": str(data.get("subreddit_name_prefixed") or ""),
                "url": f"https://www.reddit.com{data.get('permalink')}",
                "score": int(data.get("score") or 0),
                "comments": int(data.get("num_comments") or 0),
                "created_utc": int(data.get("created_utc") or 0),
                "snippet": str(data.get("selftext") or "")[:500],
            }
        )

    return posts, {
        "source": "Reddit",
        "status": "ok",
        "message": f"{len(posts)} recent Reddit signals returned. Treat as weak evidence until verified.",
    }


def _official_portal_links(query: str, location: str, country: str | None) -> list[dict[str, str]]:
    terms = quote_plus(" ".join(part for part in [query, location] if part))
    requested_country = _requested_country(country, location)
    links = []
    for portal in OFFICIAL_PORTALS:
        country_name = portal["country"].lower()
        if requested_country and country_name != "europe-wide" and country_name not in requested_country:
            if requested_country not in country_name:
                continue
        links.append(
            {
                **portal,
                "search_url": portal["url"],
                "suggested_query": terms.replace("+", " "),
            }
        )
    if not links:
        links = [
            {
                **portal,
                "search_url": portal["url"],
                "suggested_query": terms.replace("+", " "),
            }
            for portal in OFFICIAL_PORTALS[:4]
        ]
    return links


def _requested_country(country: str | None, location: str) -> str:
    if country:
        return country.lower()
    normalized_location = location.lower()
    for clue, inferred_country in COUNTRY_ALIASES.items():
        if clue in normalized_location:
            return inferred_country
    return normalized_location


def _news_signal_links(query: str, location: str) -> list[dict[str, str]]:
    signal_query = " ".join(
        part
        for part in [
            query,
            location,
            "startup funding hiring expansion careers",
        ]
        if part
    )
    encoded = quote_plus(signal_query)
    return [
        {
            "source": "Google News",
            "url": f"https://news.google.com/search?q={encoded}",
            "coverage": "Fast manual scan of recent funding and hiring articles.",
        },
        {
            "source": "GDELT",
            "url": f"https://gdelt.cloud/search?q={encoded}",
            "coverage": "Global news/story discovery. Best for company and country signals.",
        },
        {
            "source": "TechCrunch",
            "url": f"https://techcrunch.com/search/{quote_plus(signal_query).replace('+', '%20')}/",
            "coverage": "Startup funding, product launches, and expansion announcements.",
        },
        {
            "source": "Sifted",
            "url": f"https://sifted.eu/search?q={encoded}",
            "coverage": "European startup funding and hiring signals.",
        },
        {
            "source": "EU-Startups",
            "url": f"https://www.eu-startups.com/?s={encoded}",
            "coverage": "European startup funding and growth stories.",
        },
        {
            "source": "YourStory",
            "url": f"https://yourstory.com/search?q={encoded}",
            "coverage": "India startup funding, hiring, and expansion stories.",
        },
        {
            "source": "Inc42",
            "url": f"https://inc42.com/?s={encoded}",
            "coverage": "India startup funding and ecosystem signals.",
        },
        {
            "source": "Reddit manual search",
            "url": f"https://www.reddit.com/search/?q={encoded}&sort=new",
            "coverage": "Community signals, referrals, hiring chatter, founder posts.",
        },
        *[
            {
                "source": f"r/{community}",
                "url": f"https://www.reddit.com/r/{community}/search/?q={encoded}&restrict_sr=1&sort=new",
                "coverage": "Focused Reddit community search.",
            }
            for community in REDDIT_COMMUNITIES[:8]
        ],
    ]


def _source_discovery_links(query: str, location: str) -> list[dict[str, str]]:
    terms = " ".join(part for part in [query, location] if part)
    encoded = quote_plus(terms)
    google_terms = quote_plus(f"{terms} jobs")
    location_encoded = quote_plus(location)
    keyword_encoded = quote_plus(query)
    return [
        {
            "source": "LinkedIn Jobs",
            "url": f"https://www.linkedin.com/jobs/search/?keywords={keyword_encoded}&location={location_encoded}",
            "coverage": "Manual LinkedIn search. Use this instead of bulk scraping LinkedIn.",
        },
        {
            "source": "Wellfound",
            "url": f"https://wellfound.com/jobs?keyword={keyword_encoded}",
            "coverage": "Startup roles, early-stage companies, and founder-led postings.",
        },
        {
            "source": "Y Combinator Work at a Startup",
            "url": f"https://www.ycombinator.com/jobs?query={keyword_encoded}",
            "coverage": "YC startup roles and direct company career pages.",
        },
        {
            "source": "Hacker News Who is Hiring",
            "url": f"https://hn.algolia.com/?q={encoded}&type=story&tags=ask_hn",
            "coverage": "Monthly founder and engineering hiring posts.",
        },
        {
            "source": "Welcome to the Jungle",
            "url": f"https://www.welcometothejungle.com/en/jobs?query={keyword_encoded}",
            "coverage": "European startups and product/ops roles.",
        },
        {
            "source": "Google: Ashby career pages",
            "url": f"https://www.google.com/search?q=site%3Ajobs.ashbyhq.com+{google_terms}",
            "coverage": "Find company-hosted Ashby job posts and career pages.",
        },
        {
            "source": "Google: Greenhouse career pages",
            "url": f"https://www.google.com/search?q=site%3Aboards.greenhouse.io+{google_terms}",
            "coverage": "Find company-hosted Greenhouse job posts and career pages.",
        },
        {
            "source": "Google: Lever career pages",
            "url": f"https://www.google.com/search?q=site%3Ajobs.lever.co+{google_terms}",
            "coverage": "Find company-hosted Lever job posts and career pages.",
        },
        {
            "source": "Google: company careers",
            "url": f"https://www.google.com/search?q={google_terms}+%22careers%22+%22apply%22",
            "coverage": "Broad fallback for direct company application pages.",
        },
        {
            "source": "Otta / Welcome alternatives via Google",
            "url": f"https://www.google.com/search?q={google_terms}+%28%22AI+startup%22+OR+%22vertical+AI%22%29",
            "coverage": "Broad vertical-AI startup discovery without a paid API.",
        },
    ]
