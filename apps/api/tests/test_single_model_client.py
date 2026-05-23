from typing import Any

from app.models.link_analysis import FetchStrategy, LinkVerdict, RecommendedAction
from app.services.link_analysis.extraction import EvidenceSnippet, ExtractedJobPosting
from app.services.link_analysis.single_model_client import analyze_with_single_model


class _FakeResponse:
    def __init__(self, content: str | None = None) -> None:
        self._content = content

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return {
            "choices": [
                {
                    "message": {
                        "content": self._content
                        or (
                            '{"fit_score": 78, "confidence": 0.81, "verdict": "worth_exploring", '
                            '"why_fit": ["Strong product-facing RAG delivery"], '
                            '"why_not": ["Comp range is missing"], '
                            '"blocking_risks": ["Comp needs verification"], '
                            '"top_strengths": ["Evaluation rigor", "RAG systems"], '
                            '"key_questions": ["What is the team operating cadence?"], '
                            '"recommended_next_action": "apply_with_reframing", '
                            '"reasoning_summary": "Worth pursuing after a targeted resume pass.", '
                            '"adjacent_personas": [{"name": "LLM Evaluation Engineer", '
                            '"why_this_persona": "The role values release quality and eval systems.", '
                            '"fit_delta_vs_primary": 7, '
                            '"required_signals": ["Evaluation rigor"], '
                            '"missing_signals": ["Comp clarity"], '
                            '"resume_reframing": "Lead with Promptfoo and golden-set coverage.", '
                            '"interview_angle": "Talk about eval systems tied to shipping quality.", '
                            '"confidence": 0.76}]}'
                        )
                    }
                }
            ]
        }


class _FakeClient:
    def __init__(self, *, content: str | None = None, **_: Any) -> None:
        self.content = content

    def __enter__(self) -> "_FakeClient":
        return self

    def __exit__(self, *_: Any) -> None:
        return None

    def post(self, path: str, json: dict[str, Any]) -> _FakeResponse:
        assert path == "/chat/completions"
        assert json["model"]
        return _FakeResponse(self.content)


def test_analyze_with_single_model_returns_review_contract(monkeypatch: Any) -> None:
    monkeypatch.setattr(
        "app.services.link_analysis.single_model_client.settings.openai_api_key",
        "test-key",
    )
    monkeypatch.setattr(
        "app.services.link_analysis.single_model_client.httpx.Client",
        lambda *args, **kwargs: _FakeClient(**kwargs),
    )

    posting = ExtractedJobPosting(
        normalized_url="https://example.com/jobs/1",
        vendor="generic",
        fetch_strategy=FetchStrategy.static_fetch,
        title="Applied AI Engineer",
        company="Example AI",
        location="Bangalore",
        work_mode="hybrid",
        employment_type="Full-time",
        seniority="senior",
        compensation_text=None,
        posted_at_raw=None,
        jd_summary="Build user-facing AI systems.",
        responsibilities=["Own evaluation and RAG quality"],
        required_skills=["Python", "RAG", "LLM evaluation"],
        preferred_skills=["Promptfoo"],
        raw_text="Build user-facing AI systems with evaluation rigor.",
        extraction_confidence=0.8,
        evidence=[EvidenceSnippet("summary", "Summary", "Build user-facing AI systems.", 0.8)],
    )

    result = analyze_with_single_model(posting, ["Comp needs verification"], None)

    assert result.mode == "single"
    assert result.verdict == LinkVerdict.worth_exploring
    assert result.recommended_next_action == RecommendedAction.apply_with_reframing
    assert result.score_band == "70-100"
    assert result.personas[0]["name"] == "LLM Evaluation Engineer"


def test_analyze_with_single_model_falls_back_to_coherent_action(monkeypatch: Any) -> None:
    monkeypatch.setattr(
        "app.services.link_analysis.single_model_client.settings.openai_api_key",
        "test-key",
    )
    monkeypatch.setattr(
        "app.services.link_analysis.single_model_client.httpx.Client",
        lambda *args, **kwargs: _FakeClient(
            content=(
                '{"fit_score": 74, "confidence": 0.75, "verdict": "worth_exploring", '
                '"why_fit": ["Good fit"], '
                '"why_not": ["Needs minor tailoring"], '
                '"blocking_risks": [], '
                '"top_strengths": ["RAG"], '
                '"key_questions": ["Who owns the product?"], '
                '"recommended_next_action": "needs_review", '
                '"reasoning_summary": "Worth pursuing with resume tailoring.", '
                '"adjacent_personas": []}'
            )
        ),
    )

    posting = ExtractedJobPosting(
        normalized_url="",
        vendor="manual",
        fetch_strategy=FetchStrategy.static_fetch,
        title="Applied AI Engineer",
        company="Example AI",
        location="Bangalore",
        work_mode=None,
        employment_type=None,
        seniority="mid",
        compensation_text=None,
        posted_at_raw=None,
        jd_summary="Build AI products.",
        responsibilities=["Build RAG systems"],
        required_skills=["Python"],
        preferred_skills=[],
        raw_text="Build AI products.",
        extraction_confidence=0.9,
        evidence=[EvidenceSnippet("manual", "Job description", "Build AI products.", 0.9)],
    )

    result = analyze_with_single_model(posting, [], None)

    assert result.verdict == LinkVerdict.worth_exploring
    assert result.recommended_next_action == RecommendedAction.apply_with_reframing
