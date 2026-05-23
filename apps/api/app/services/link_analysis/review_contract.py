from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from app.models.link_analysis import DisagreementLevel, LinkVerdict, RecommendedAction


@dataclass(frozen=True)
class ParsedBallot:
    label: str
    provider: str
    model: str
    score: float
    confidence: float
    verdict: str
    why_fit: list[str]
    why_not: list[str]
    blocking_risks: list[str]
    top_strengths: list[str]
    key_questions: list[str]
    recommended_next_action: str
    adjacent_personas: list[dict[str, Any]]
    reasoning_summary: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class ReviewAnalysisResult:
    mode: Literal["single", "council"]
    score_band: str
    confidence: float
    disagreement_level: DisagreementLevel | None
    verdict: LinkVerdict
    recommended_next_action: RecommendedAction
    why_fit_summary: str
    why_not_summary: str
    top_strengths: list[str]
    blocking_risks: list[str]
    key_questions: list[str]
    recommended_steps: list[str]
    personas: list[dict[str, Any]]
    consensus_summary: str
    dissent_summary: str
    raw_result: dict[str, Any]
    models_used: list[dict[str, str]]
    ballots: list[ParsedBallot]
    latency_ms: int | None


def normalize_action(value: str) -> RecommendedAction:
    if value in RecommendedAction._value2member_map_:
        return RecommendedAction(value)
    return RecommendedAction.needs_review


def normalize_verdict(value: str, disagreement: DisagreementLevel | None) -> LinkVerdict:
    if disagreement == DisagreementLevel.high:
        return LinkVerdict.needs_review
    if value in LinkVerdict._value2member_map_:
        return LinkVerdict(value)
    return LinkVerdict.needs_review


def top_ranked(items: list[str], limit: int) -> list[str]:
    seen: dict[str, int] = {}
    for item in items:
        compact = " ".join(item.split())
        if compact:
            seen[compact] = seen.get(compact, 0) + 1
    ranked = sorted(seen.items(), key=lambda pair: (-pair[1], pair[0]))
    return [item for item, _ in ranked[:limit]]
