from dataclasses import dataclass

from app.models.company import Company, CompanyStage
from app.models.role import FitVerdict, Role, WorkMode
from app.models.signal import RoleSignal, WlbSignal

DIMENSION_KEYS = (
    "product_ownership",
    "shipping_speed",
    "llm_rag_depth",
    "compensation",
    "ist_daytime",
    "workload_boundaries",
    "growth_non_monotony",
    "company_stage",
    "location",
    "mission_alignment",
    "side_project_compatibility",
)


DEFAULT_WEIGHTS = {
    "product_ownership": 15,
    "shipping_speed": 12,
    "llm_rag_depth": 12,
    "compensation": 12,
    "ist_daytime": 10,
    "workload_boundaries": 10,
    "growth_non_monotony": 8,
    "company_stage": 7,
    "location": 7,
    "mission_alignment": 4,
    "side_project_compatibility": 3,
}


@dataclass(frozen=True)
class ScoreOutcome:
    weighted_score: float
    dimension_scores: dict[str, int]
    dimension_reasoning: dict[str, str]
    dealbreakers: list[str]
    verdict: FitVerdict
    confidence: float


def _has_keyword(text: str, keywords: set[str]) -> bool:
    lowered = text.lower()
    return any(keyword in lowered for keyword in keywords)


def detect_dealbreakers(role: Role, signal: RoleSignal | None) -> list[str]:
    text = " ".join(
        [
            role.title,
            role.jd_summary or "",
            " ".join(role.responsibilities),
            " ".join(role.required_skills),
        ]
    ).lower()

    blockers: list[str] = []

    if _has_keyword(text, {"night shift", "us overlap", "eu overlap", "timezone overlap"}):
        blockers.append("Night meetings or regular US/EU overlap")

    if _has_keyword(text, {"client site", "forward deployed", "customer account on-call", "pre-sales"}):
        blockers.append("Client-facing / forward-deployed support role")

    if _has_keyword(text, {"technical spoc", "available when clients", "customer escalation"}):
        blockers.append("Always-on client SPOC expectations")

    if _has_keyword(text, {"maintenance", "production support only", "ticket queue"}):
        blockers.append("Maintenance/support-heavy role")

    if signal and signal.compensation_max_lpa is not None and float(signal.compensation_max_lpa) < 40.0:
        blockers.append("Compensation below 40 LPA without equity signal")

    return blockers


def _score_compensation(signal: RoleSignal | None) -> tuple[int, str]:
    if not signal or signal.compensation_max_lpa is None:
        return 4, "Compensation unconfirmed."

    min_lpa = float(signal.compensation_min_lpa or 0)
    max_lpa = float(signal.compensation_max_lpa)

    if min_lpa >= 50:
        return 10, "Compensation estimate strongly clears 50+ LPA target."
    if max_lpa >= 50:
        return 8, "Compensation range can reach 50+ LPA; verify banding."
    if max_lpa >= 40:
        return 5, "Compensation is likely in 40-50 LPA range with uncertainty."
    return 2, "Compensation likely below preferred threshold."


def _score_stage(company: Company) -> tuple[int, str]:
    match company.stage:
        case CompanyStage.series_c | CompanyStage.pre_ipo:
            return 10, "Series C+ / pre-IPO stage aligns with preference."
        case CompanyStage.series_b:
            return 7, "Series B is close to target growth stage."
        case CompanyStage.public:
            return 6, "Public company can be stable but less ownership-heavy."
        case CompanyStage.private:
            return 6, "Private stage is viable but may have mixed ownership opportunities."
        case _:
            return 4, "Stage not ideal or unconfirmed."


def score_role(
    role: Role,
    company: Company,
    signal: RoleSignal | None,
    custom_weights: dict[str, int] | None = None,
) -> ScoreOutcome:
    weights = DEFAULT_WEIGHTS | (custom_weights or {})
    dimension_scores: dict[str, int] = {}
    dimension_reasoning: dict[str, str] = {}

    dealbreakers = detect_dealbreakers(role, signal)
    if dealbreakers:
        return ScoreOutcome(
            weighted_score=0.0,
            dimension_scores=dict.fromkeys(DIMENSION_KEYS, 0),
            dimension_reasoning=dict.fromkeys(DIMENSION_KEYS, "Dealbreaker triggered."),
            dealbreakers=dealbreakers,
            verdict=FitVerdict.blocked,
            confidence=0.9,
        )

    title_text = f"{role.title} {role.jd_summary or ''}".lower()
    role_text = " ".join(role.responsibilities + role.required_skills).lower()

    product_ownership = 8 if _has_keyword(title_text + role_text, {"own", "end-to-end"}) else 6
    dimension_scores["product_ownership"] = product_ownership
    dimension_reasoning["product_ownership"] = "Ownership language is present in role scope."

    shipping_speed = 8 if _has_keyword(role_text, {"ship", "production", "user-facing"}) else 6
    dimension_scores["shipping_speed"] = shipping_speed
    dimension_reasoning["shipping_speed"] = "Role includes regular shipping expectations."

    llm_score = 9 if _has_keyword(role_text, {"rag", "llm", "vector", "prompt"}) else 5
    dimension_scores["llm_rag_depth"] = llm_score
    dimension_reasoning["llm_rag_depth"] = "Core stack includes LLM and retrieval workflows."

    comp_score, comp_reason = _score_compensation(signal)
    dimension_scores["compensation"] = comp_score
    dimension_reasoning["compensation"] = comp_reason

    ist_daytime = 8
    if _has_keyword(role_text, {"us overlap", "night shift", "global handoff"}):
        ist_daytime = 2
    dimension_scores["ist_daytime"] = ist_daytime
    dimension_reasoning["ist_daytime"] = "No explicit timezone mismatch detected."

    workload_boundaries = 7
    if _has_keyword(role_text, {"customer escalation", "technical spoc", "client"}):
        workload_boundaries = 3
    dimension_scores["workload_boundaries"] = workload_boundaries
    dimension_reasoning["workload_boundaries"] = "Scope appears IC-oriented with product emphasis."

    growth_non_monotony = 8 if _has_keyword(role_text, {"build", "new", "platform"}) else 5
    dimension_scores["growth_non_monotony"] = growth_non_monotony
    dimension_reasoning["growth_non_monotony"] = "Role implies new build and iteration work."

    stage_score, stage_reason = _score_stage(company)
    dimension_scores["company_stage"] = stage_score
    dimension_reasoning["company_stage"] = stage_reason

    location_score = 9 if (role.location_city or "").lower().startswith(("bangalore", "mumbai")) else 5
    if role.work_mode == WorkMode.remote:
        location_score = max(location_score, 8)
    dimension_scores["location"] = location_score
    dimension_reasoning["location"] = "Location/work mode aligns with Bangalore-Mumbai preference."

    mission_score = 6 if _has_keyword(company.one_liner or "", {"india", "regional", "education"}) else 4
    dimension_scores["mission_alignment"] = mission_score
    dimension_reasoning["mission_alignment"] = "Mission fit is moderate unless explicit India-scale impact is clear."

    side_project_score = 7
    if signal and signal.wlb_signal == WlbSignal.mixed:
        side_project_score = 5
    elif signal and signal.wlb_signal == WlbSignal.poor:
        side_project_score = 2
    dimension_scores["side_project_compatibility"] = side_project_score
    dimension_reasoning["side_project_compatibility"] = "WLB proxy used to estimate side-project compatibility."

    weighted_total = sum(dimension_scores[key] * weights.get(key, 0) for key in DIMENSION_KEYS)
    max_weight = sum(weights.get(key, 0) for key in DIMENSION_KEYS)
    weighted_score = (weighted_total / max_weight) * 10 if max_weight else 0.0

    if weighted_score >= 70:
        verdict = FitVerdict.strong_fit
    elif weighted_score >= 50:
        verdict = FitVerdict.worth_exploring
    elif weighted_score >= 30:
        verdict = FitVerdict.weak_fit
    else:
        verdict = FitVerdict.skip

    confidence = 0.75 if role.source_type != "seed_catalog" else 0.45

    return ScoreOutcome(
        weighted_score=round(weighted_score, 2),
        dimension_scores=dimension_scores,
        dimension_reasoning=dimension_reasoning,
        dealbreakers=[],
        verdict=verdict,
        confidence=confidence,
    )
