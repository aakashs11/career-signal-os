from app.models.link_analysis import FetchStrategy
from app.services.link_analysis.extraction import _generic_extract, build_manual_job_posting


def test_generic_extract_parses_greenhouse_title_company_and_location() -> None:
    html = """
    <html>
      <head>
        <title>Job Application for Software Engineer, Developer Productivity, AI Tools at Thinking Machines Lab</title>
        <meta property="og:title" content="Software Engineer, Developer Productivity, AI Tools" />
        <meta property="og:description" content="San Francisco" />
      </head>
      <body>
        <div class="logo">
          <img alt="Thinking Machines Lab Logo" />
        </div>
        <h1>Software Engineer, Developer Productivity, AI Tools</h1>
        <div class="job__location">San Francisco</div>
        <p>Build secure, reproducible agent sandboxes for remote dev and CI testing.</p>
      </body>
    </html>
    """

    extracted = _generic_extract(
        "https://job-boards.greenhouse.io/thinkingmachines/jobs/5111543008",
        html,
        "greenhouse",
        FetchStrategy.ats_parser,
    )

    assert extracted.title == "Software Engineer, Developer Productivity, AI Tools"
    assert extracted.company == "Thinking Machines Lab"
    assert extracted.location == "San Francisco"
    assert extracted.work_mode == "remote"


def test_build_manual_job_posting_uses_pasted_fields_and_text() -> None:
    posting = build_manual_job_posting(
        title="Senior Applied AI Engineer",
        company="Example AI",
        location="Bangalore",
        source_url="https://example.com/jobs/123",
        job_description="""
        About the role

        Build production RAG systems and LLM evaluations.

        Responsibilities:
        - Own the retrieval and evaluation pipeline
        - Work with product and platform teams

        Requirements:
        - Python
        - FastAPI
        - RAG

        Preferred:
        - Promptfoo
        - Docker
        """,
    )

    assert posting.title == "Senior Applied AI Engineer"
    assert posting.company == "Example AI"
    assert posting.location == "Bangalore"
    assert posting.normalized_url == "https://example.com/jobs/123"
    assert posting.work_mode is None
    assert "Own the retrieval and evaluation pipeline" in posting.responsibilities
    assert "Python" in posting.required_skills
    assert "Promptfoo" in posting.preferred_skills
