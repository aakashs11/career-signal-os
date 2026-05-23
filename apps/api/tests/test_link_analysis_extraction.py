from app.models.link_analysis import FetchStrategy
from app.services.link_analysis.extraction import (
    _extract_from_structured_data,
    heuristic_risks_from_posting,
)


def test_structured_data_extraction_prefers_json_ld() -> None:
    html = """
    <html>
      <head>
        <meta property="og:site_name" content="Example AI" />
        <script type="application/ld+json">
          {
            "@context": "https://schema.org",
            "@type": "JobPosting",
            "title": "Senior Applied AI Engineer",
            "description": "<p>Build user-facing AI copilots.</p><h3>Responsibilities</h3><ul><li>Own RAG systems</li></ul><h3>Requirements</h3><ul><li>Python</li><li>LLM evaluation</li></ul>",
            "datePosted": "2025-03-24",
            "employmentType": "Full-time",
            "hiringOrganization": {"name": "Example AI"},
            "jobLocation": {
              "@type": "Place",
              "address": {
                "addressLocality": "Bengaluru",
                "addressRegion": "Karnataka",
                "addressCountry": "IN"
              }
            }
          }
        </script>
      </head>
      <body>
        <h1>Fallback title</h1>
      </body>
    </html>
    """

    posting = _extract_from_structured_data(
        "https://boards.greenhouse.io/example/jobs/123",
        html,
        "greenhouse",
        FetchStrategy.ats_parser,
    )

    assert posting is not None
    assert posting.title == "Senior Applied AI Engineer"
    assert posting.company == "Example AI"
    assert posting.location == "Bengaluru, Karnataka, IN"
    assert posting.employment_type == "Full-time"
    assert posting.required_skills == ["Python", "LLM evaluation"]
    assert posting.responsibilities == ["Own RAG systems"]
    assert posting.extraction_confidence >= 0.7


def test_heuristic_risks_detect_blockers() -> None:
    html = """
    <html>
      <head>
        <script type="application/ld+json">
          {
            "@context": "https://schema.org",
            "@type": "JobPosting",
            "title": "AI Solutions Engineer",
            "description": "<p>This role requires global overlap, customer-facing work, and production support rotation.</p>",
            "hiringOrganization": {"name": "Risky Co"}
          }
        </script>
      </head>
      <body></body>
    </html>
    """

    posting = _extract_from_structured_data(
        "https://example.com/jobs/1",
        html,
        "generic",
        FetchStrategy.static_fetch,
    )

    assert posting is not None
    risks, evidence = heuristic_risks_from_posting(posting)

    assert "Night meetings or regular timezone overlap" in risks
    assert "Client-facing or forward-deployed expectations" in risks
    assert "Support-heavy maintenance role" in risks
    assert len(evidence) == 3
