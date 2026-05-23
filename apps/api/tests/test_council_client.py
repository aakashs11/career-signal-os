from typing import Any

from app.models.link_analysis import (
    DisagreementLevel,
    FetchStrategy,
    LinkVerdict,
    RecommendedAction,
)
from app.services.link_analysis.council_client import analyze_with_council
from app.services.link_analysis.extraction import EvidenceSnippet, ExtractedJobPosting


class _FakeResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return self._payload


class _FakeClient:
    def __init__(self, payload: dict[str, Any], **_: Any) -> None:
        self._payload = payload

    def __enter__(self) -> "_FakeClient":
        return self

    def __exit__(self, *_: Any) -> None:
        return None

    def post(self, path: str, json: dict[str, Any]) -> _FakeResponse:
        assert path == "/deliberate"
        assert json["protocol"] in {"debate", "vote", "critique", "synthesize", "mav"}
        return _FakeResponse(self._payload)


def test_analyze_with_council_aggregates_ballots(monkeypatch: Any) -> None:
    payload = {
        "debateRounds": [
            {
                "responses": [
                    {
                        "label": "ModelA",
                        "provider": "openai",
                        "model": "gpt-5",
                        "content": '{"fit_score": 80, "confidence": 0.82, "verdict": "worth_exploring", "why_fit": ["Strong RAG ownership"], "why_not": ["Comp band unconfirmed"], "blocking_risks": ["Comp needs verification"], "top_strengths": ["LLM evaluation depth"], "key_questions": ["How much ownership is real?"], "recommended_next_action": "apply_with_reframing", "reasoning_summary": "Strong applied AI fit, but the ownership scope should be verified.", "adjacent_personas": [{"name": "LLM Evaluation Engineer", "why_this_persona": "The JD emphasizes evaluation quality and release confidence.", "fit_delta_vs_primary": 8, "required_signals": ["Evaluation rigor"], "missing_signals": ["Explicit hiring signal"], "resume_reframing": "Lead with Promptfoo and golden set coverage.", "interview_angle": "Talk about building eval systems that correlate with SME judgment.", "confidence": 0.78}]}'
                    },
                    {
                        "label": "ModelB",
                        "provider": "openai",
                        "model": "gpt-5-mini",
                        "content": '{"fit_score": 74, "confidence": 0.76, "verdict": "worth_exploring", "why_fit": ["Product-facing AI shipping"], "why_not": ["Timezone expectations unclear"], "blocking_risks": ["Timezone needs verification"], "top_strengths": ["RAG delivery"], "key_questions": ["What is the meeting cadence?"], "recommended_next_action": "apply_with_reframing", "reasoning_summary": "This is viable if the team operates largely in IST.", "adjacent_personas": [{"name": "LLM Evaluation Engineer", "why_this_persona": "Evaluation is central to risk reduction here.", "fit_delta_vs_primary": 6, "required_signals": ["Evaluation rigor"], "missing_signals": ["Comp clarity"], "resume_reframing": "Frame your work as product quality systems, not only models.", "interview_angle": "Emphasize measurable gains from eval harnesses.", "confidence": 0.72}]}'
                    },
                    {
                        "label": "ModelC",
                        "provider": "openai",
                        "model": "o4-mini",
                        "content": '{"fit_score": 78, "confidence": 0.79, "verdict": "worth_exploring", "why_fit": ["Strong AI product systems"], "why_not": ["Compensation range absent"], "blocking_risks": ["Comp needs verification"], "top_strengths": ["System ownership"], "key_questions": ["What is the total comp band?"], "recommended_next_action": "apply_with_reframing", "reasoning_summary": "Likely worth pursuing with a better-framed story and early comp validation.", "adjacent_personas": [{"name": "LLM Evaluation Engineer", "why_this_persona": "The role likely values evaluation as a shipping gate.", "fit_delta_vs_primary": 7, "required_signals": ["Evaluation rigor"], "missing_signals": ["Comp clarity"], "resume_reframing": "Tie eval work to launch velocity and quality outcomes.", "interview_angle": "Lead with eval frameworks and correlation to human judgment.", "confidence": 0.74}]}'
                    }
                ]
            }
        ],
        "synthesis": "Council agrees the role is promising but needs compensation and operating-cadence validation.",
        "metadata": {"totalLatencyMs": 1820}
    }

    monkeypatch.setattr(
        "app.services.link_analysis.council_client.httpx.Client",
        lambda *args, **kwargs: _FakeClient(payload, **kwargs),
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

    result = analyze_with_council(posting, ["Comp needs verification"], None)

    assert result.verdict == LinkVerdict.worth_exploring
    assert result.recommended_next_action == RecommendedAction.apply_with_reframing
    assert result.disagreement_level == DisagreementLevel.low
    assert result.score_band == "74-80"
    assert result.personas[0]["name"] == "LLM Evaluation Engineer"
    assert "Comp needs verification" in result.blocking_risks
