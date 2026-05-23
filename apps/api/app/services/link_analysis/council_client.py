from __future__ import annotations

import json
import statistics
from typing import Any, cast

import httpx

from app.core.config import get_settings
from app.models.link_analysis import DisagreementLevel, RecommendedAction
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


def _council_models() -> tuple[list[dict[str, str]], dict[str, str]]:
    available_providers = {
        "openai": bool(settings.openai_api_key),
        "gemini": bool(settings.gemini_api_key),
        "anthropic": bool(settings.anthropic_api_key),
    }

    if all(available_providers.values()):
        models = [
            {"provider": "openai", "model": "gpt-5", "label": "ModelA"},
            {"provider": "gemini", "model": "gemini-2.5-pro", "label": "ModelB"},
            {"provider": "anthropic", "model": "claude-sonnet-4-6-20250514", "label": "ModelC"},
        ]
        chairman = {"provider": "anthropic", "model": "claude-sonnet-4-6-20250514", "label": "Chairman"}
    else:
        models = [
            {"provider": "openai", "model": "gpt-4.1", "label": "ModelA"},
            {"provider": "openai", "model": "gpt-4.1-mini", "label": "ModelB"},
            {"provider": "openai", "model": "gpt-4o-mini", "label": "ModelC"},
        ]
        chairman = {"provider": "openai", "model": "gpt-4.1", "label": "Chairman"}

    return models, chairman


def _build_question(posting: ExtractedJobPosting, heuristic_risks: list[str], target_persona: str | None) -> str:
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
        f"Prefer the target persona override if it is plausible: {target_persona}.\n"
        if target_persona
        else ""
    )

    return (
        "You are one member of a rigorous hiring-fit council.\n"
        "Return strict JSON only, with no markdown fences.\n"
        "Think like a career strategist optimizing decision quality, not application volume.\n"
        "Use the candidate profile, job posting, and heuristic risk cues below.\n"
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
        raise ValueError("No JSON object found in council response")
    parsed = json.loads(value[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("Council response JSON must be an object")
    return cast(dict[str, Any], parsed)
def _aggregate_personas(ballots: list[ParsedBallot]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for ballot in ballots:
        for persona in ballot.adjacent_personas:
            name = str(persona.get("name", "")).strip()
            if not name:
                continue
            grouped.setdefault(name, []).append(persona)

    merged: list[dict[str, Any]] = []
    for name, persona_group in grouped.items():
        merged.append(
            {
                "name": name,
                "why_this_persona": " ".join(
                    top_ranked(
                        [str(persona.get("why_this_persona", "")) for persona in persona_group],
                        2,
                    )
                ),
                "fit_delta_vs_primary": round(
                    statistics.mean(
                        [float(persona.get("fit_delta_vs_primary", 0.0)) for persona in persona_group]
                    ),
                    1,
                ),
                "required_signals": top_ranked(
                    [
                        signal
                        for persona in persona_group
                        for signal in persona.get("required_signals", [])
                    ],
                    4,
                ),
                "missing_signals": top_ranked(
                    [
                        signal
                        for persona in persona_group
                        for signal in persona.get("missing_signals", [])
                    ],
                    4,
                ),
                "resume_reframing": " ".join(
                    top_ranked(
                        [str(persona.get("resume_reframing", "")) for persona in persona_group],
                        2,
                    )
                ),
                "interview_angle": " ".join(
                    top_ranked(
                        [str(persona.get("interview_angle", "")) for persona in persona_group],
                        2,
                    )
                ),
                "confidence": round(
                    statistics.mean([float(persona.get("confidence", 0.5)) for persona in persona_group]),
                    2,
                ),
            }
        )

    merged.sort(key=lambda item: item["confidence"], reverse=True)
    return merged[:3]


def _parse_ballots(result: dict[str, Any]) -> list[ParsedBallot]:
    final_round = result.get("debateRounds", [])
    responses = final_round[-1]["responses"] if final_round else result.get("responses", [])
    parsed: list[ParsedBallot] = []

    for response in responses:
        payload = _extract_json(str(response["content"]))
        parsed.append(
            ParsedBallot(
                label=str(response["label"]),
                provider=str(response["provider"]),
                model=str(response["model"]),
                score=float(payload.get("fit_score", 50.0)),
                confidence=float(payload.get("confidence", 0.5)),
                verdict=str(payload.get("verdict", "needs_review")),
                why_fit=[str(item) for item in payload.get("why_fit", [])][:3],
                why_not=[str(item) for item in payload.get("why_not", [])][:3],
                blocking_risks=[str(item) for item in payload.get("blocking_risks", [])][:4],
                top_strengths=[str(item) for item in payload.get("top_strengths", [])][:4],
                key_questions=[str(item) for item in payload.get("key_questions", [])][:3],
                recommended_next_action=str(payload.get("recommended_next_action", "needs_review")),
                adjacent_personas=[
                    item for item in payload.get("adjacent_personas", []) if isinstance(item, dict)
                ][:3],
                reasoning_summary=str(payload.get("reasoning_summary", "")),
                payload=payload,
            )
        )

    if not parsed:
        raise ValueError("Council returned no parseable ballots")

    return parsed


def analyze_with_council(
    posting: ExtractedJobPosting,
    heuristic_risks: list[str],
    target_persona_override: str | None,
) -> ReviewAnalysisResult:
    models, chairman = _council_models()
    question = _build_question(posting, heuristic_risks, target_persona_override)

    payload = {
        "question": question,
        "protocol": settings.council_protocol,
        "models": models,
        "chairman": chairman,
        "maxRounds": settings.council_max_rounds,
        "adaptiveStop": True,
        "anonymize": True,
    }

    with httpx.Client(base_url=settings.council_bridge_url, timeout=180.0) as client:
        response = client.post("/deliberate", json=payload)
        response.raise_for_status()
        result = response.json()

    ballots = _parse_ballots(result)
    scores = [ballot.score for ballot in ballots]
    confidences = [ballot.confidence for ballot in ballots]
    score_min = round(min(scores))
    score_max = round(max(scores))
    confidence = round(statistics.mean(confidences), 2)

    verdicts = {ballot.verdict for ballot in ballots}
    score_spread = score_max - score_min
    if score_spread <= 10 and len(verdicts) == 1:
        disagreement = DisagreementLevel.low
    elif score_spread <= 25 and len(verdicts) <= 2:
        disagreement = DisagreementLevel.medium
    else:
        disagreement = DisagreementLevel.high

    dominant_verdict = statistics.multimode([ballot.verdict for ballot in ballots])[0]
    recommended_action = statistics.multimode(
        [ballot.recommended_next_action for ballot in ballots]
    )[0]

    why_fit = top_ranked(
        [item for ballot in ballots for item in ballot.why_fit],
        3,
    )
    why_not = top_ranked(
        [item for ballot in ballots for item in ballot.why_not],
        3,
    )
    blocking_risks = top_ranked(
        heuristic_risks + [item for ballot in ballots for item in ballot.blocking_risks],
        4,
    )
    top_strengths = top_ranked(
        [item for ballot in ballots for item in ballot.top_strengths],
        4,
    )
    key_questions = top_ranked(
        [item for ballot in ballots for item in ballot.key_questions],
        3,
    )
    personas = _aggregate_personas(ballots)

    recommended_steps = []
    normalized_action = normalize_action(recommended_action)
    if normalized_action == RecommendedAction.apply_now:
        recommended_steps = [
            "Apply with a tailored resume focused on system ownership and evaluation rigor.",
            "Lead interviews with measurable RAG and eval outcomes.",
        ]
    elif normalized_action == RecommendedAction.apply_with_reframing:
        recommended_steps = [
            "Reframe your story toward the strongest adjacent persona before applying.",
            "Adjust the resume summary and project bullets to match the target persona.",
        ]
    elif normalized_action == RecommendedAction.monitor:
        recommended_steps = [
            "Do not apply yet; verify the open questions first.",
            "Revisit after checking manager expectations, timezone norms, and comp banding.",
        ]
    else:
        recommended_steps = [
            "Treat this role as low priority until new evidence changes the fit signal.",
        ]

    dissenting_ballots = [
        f"{ballot.label} ({ballot.provider}/{ballot.model}) scored {ballot.score:.0f} with verdict {ballot.verdict}"
        for ballot in ballots
        if ballot.verdict != dominant_verdict or abs(ballot.score - statistics.mean(scores)) > 10
    ]

    return ReviewAnalysisResult(
        mode="council",
        score_band=f"{score_min}-{score_max}",
        confidence=confidence,
        disagreement_level=disagreement,
        verdict=normalize_verdict(dominant_verdict, disagreement),
        recommended_next_action=normalized_action,
        why_fit_summary=" ".join(why_fit),
        why_not_summary=" ".join(why_not),
        top_strengths=top_strengths,
        blocking_risks=blocking_risks,
        key_questions=key_questions,
        recommended_steps=recommended_steps,
        personas=personas,
        consensus_summary=result.get("synthesis") or "Council converged on a structured fit assessment.",
        dissent_summary="; ".join(dissenting_ballots) if dissenting_ballots else "Minimal dissent.",
        raw_result=result,
        models_used=models,
        ballots=ballots,
        latency_ms=result.get("metadata", {}).get("totalLatencyMs"),
    )
