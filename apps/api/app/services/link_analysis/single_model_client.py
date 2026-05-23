from __future__ import annotations

import json
from typing import Any, cast

import httpx

from app.core.config import get_settings
from app.models.link_analysis import RecommendedAction
from app.services.candidate_profile import build_candidate_profile_prompt
from app.services.link_analysis.extraction import ExtractedJobPosting
from app.services.link_analysis.review_contract import (
    ParsedBallot,
    ReviewAnalysisResult,
    normalize_action,
    normalize_verdict,
    top_ranked,
)

settings = get_settings()


def _single_model_name() -> str:
    return settings.single_review_model


def _score_band(score: float) -> str:
    if score >= 70:
        return "70-100"
    if score >= 50:
        return "50-69"
    if score >= 30:
        return "30-49"
    return "0-29"


def _fallback_action(verdict: str, fit_score: float) -> RecommendedAction:
    if verdict == "strong_fit":
        return RecommendedAction.apply_now
    if verdict == "worth_exploring":
        return RecommendedAction.apply_with_reframing if fit_score >= 50 else RecommendedAction.monitor
    if verdict in {"weak_fit", "skip", "blocked"}:
        return RecommendedAction.skip
    if fit_score >= 70:
        return RecommendedAction.apply_with_reframing
    if fit_score >= 50:
        return RecommendedAction.monitor
    return RecommendedAction.needs_review


def _build_question(
    posting: ExtractedJobPosting,
    heuristic_risks: list[str],
    target_persona_override: str | None,
) -> str:
    schema = {
        "fit_score": "number 0-100",
        "confidence": "number 0-1",
        "verdict": "one of strong_fit, worth_exploring, weak_fit, skip, blocked, needs_review",
        "why_fit": ["max 3 short bullets"],
        "why_not": ["max 3 short bullets"],
        "blocking_risks": ["max 4 short bullets"],
        "top_strengths": ["max 4 short bullets"],
        "key_questions": ["max 3 questions to verify in interview"],
        "recommended_next_action": "one of apply_now, apply_with_reframing, monitor, skip, needs_review",
        "reasoning_summary": "2-3 sentence explanation",
        "adjacent_personas": [
            {
                "name": "role archetype",
                "why_this_persona": "1-2 sentence explanation",
                "fit_delta_vs_primary": "number from -30 to 30",
                "required_signals": ["list"],
                "missing_signals": ["list"],
                "resume_reframing": "1-2 sentence guidance",
                "interview_angle": "1-2 sentence pitch",
                "confidence": "number 0-1",
            }
        ],
    }

    persona_instruction = (
        f"Prefer the target persona override if it is plausible: {target_persona_override}.\n"
        if target_persona_override
        else ""
    )

    return (
        "Return strict JSON only, with no markdown fences.\n"
        "You are reviewing whether this role is worth pursuing for one candidate.\n"
        "Optimize for decision quality over application volume.\n"
        "Do not hide uncertainty. If evidence is weak, lower confidence and use needs_review.\n\n"
        f"{build_candidate_profile_prompt()}\n\n"
        f"Job title: {posting.title}\n"
        f"Company: {posting.company}\n"
        f"Location: {posting.location or 'Unknown'}\n"
        f"Work mode: {posting.work_mode or 'Unknown'}\n"
        f"Seniority: {posting.seniority or 'Unknown'}\n"
        f"Compensation text: {posting.compensation_text or 'Unknown'}\n"
        f"Summary: {posting.jd_summary or 'Unknown'}\n"
        f"Responsibilities: {posting.responsibilities}\n"
        f"Required skills: {posting.required_skills}\n"
        f"Preferred skills: {posting.preferred_skills}\n"
        f"Heuristic risks already detected: {heuristic_risks}\n"
        f"{persona_instruction}\n"
        f"Output schema: {json.dumps(schema)}"
    )


def _extract_json(value: str) -> dict[str, Any]:
    value = value.strip()
    if value.startswith("```"):
        value = value.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    start = value.find("{")
    end = value.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in single-model response")
    parsed = json.loads(value[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("Single-model response JSON must be an object")
    return cast(dict[str, Any], parsed)


def analyze_with_single_model(
    posting: ExtractedJobPosting,
    heuristic_risks: list[str],
    target_persona_override: str | None,
) -> ReviewAnalysisResult:
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required for the default pasted-link review flow.")

    base_url = (settings.openai_base_url or "https://api.openai.com/v1").rstrip("/")
    payload = {
        "model": _single_model_name(),
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": "Return only valid JSON. Be direct, skeptical, and concise.",
            },
            {
                "role": "user",
                "content": _build_question(posting, heuristic_risks, target_persona_override),
            },
        ],
    }

    with httpx.Client(
        base_url=base_url,
        timeout=90.0,
        headers={
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        },
    ) as client:
        response = client.post("/chat/completions", json=payload)
        response.raise_for_status()
        result = response.json()

    raw_content = str(result["choices"][0]["message"]["content"])
    parsed = _extract_json(raw_content)
    fit_score = float(parsed.get("fit_score", 50.0))
    confidence = round(float(parsed.get("confidence", 0.5)), 2)
    verdict = normalize_verdict(str(parsed.get("verdict", "needs_review")), None)
    recommended_action = normalize_action(str(parsed.get("recommended_next_action", "needs_review")))
    if recommended_action == RecommendedAction.needs_review and verdict.value in {"strong_fit", "worth_exploring"}:
        recommended_action = _fallback_action(verdict.value, fit_score)

    recommended_steps: list[str]
    if recommended_action == RecommendedAction.apply_now:
        recommended_steps = [
            "Attach the closest resume and tailor only the highest-signal sections.",
            "Apply while the role is still fresh.",
        ]
    elif recommended_action == RecommendedAction.apply_with_reframing:
        recommended_steps = [
            "Link the best existing resume and reframe it for the strongest persona match.",
            "Decide whether to apply after the resume is tailored.",
        ]
    elif recommended_action == RecommendedAction.monitor:
        recommended_steps = [
            "Do not apply yet. Verify the open questions first.",
        ]
    else:
        recommended_steps = [
            "Treat this role as low priority unless better evidence appears.",
        ]

    why_fit = [str(item) for item in parsed.get("why_fit", [])][:3]
    why_not = [str(item) for item in parsed.get("why_not", [])][:3]
    blocking_risks = top_ranked(
        heuristic_risks + [str(item) for item in parsed.get("blocking_risks", [])],
        4,
    )
    top_strengths = top_ranked([str(item) for item in parsed.get("top_strengths", [])], 4)
    key_questions = top_ranked([str(item) for item in parsed.get("key_questions", [])], 3)
    personas = [
        item for item in parsed.get("adjacent_personas", []) if isinstance(item, dict)
    ][:3]

    ballot = ParsedBallot(
        label="PrimaryModel",
        provider="openai",
        model=_single_model_name(),
        score=fit_score,
        confidence=confidence,
        verdict=str(parsed.get("verdict", "needs_review")),
        why_fit=why_fit,
        why_not=why_not,
        blocking_risks=blocking_risks,
        top_strengths=top_strengths,
        key_questions=key_questions,
        recommended_next_action=recommended_action.value,
        adjacent_personas=personas,
        reasoning_summary=str(parsed.get("reasoning_summary", "")),
        payload=parsed,
    )

    return ReviewAnalysisResult(
        mode="single",
        score_band=_score_band(fit_score),
        confidence=confidence,
        disagreement_level=None,
        verdict=verdict,
        recommended_next_action=recommended_action,
        why_fit_summary=" ".join(why_fit),
        why_not_summary=" ".join(why_not),
        top_strengths=top_strengths,
        blocking_risks=blocking_risks,
        key_questions=key_questions,
        recommended_steps=recommended_steps,
        personas=personas,
        consensus_summary=str(parsed.get("reasoning_summary", "")) or "Single-model review complete.",
        dissent_summary="Second-opinion council was not used for this review.",
        raw_result=result,
        models_used=[{"provider": "openai", "model": _single_model_name(), "label": "PrimaryModel"}],
        ballots=[ballot],
        latency_ms=None,
    )
