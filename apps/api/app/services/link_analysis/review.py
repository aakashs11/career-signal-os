from __future__ import annotations

from app.core.config import get_settings
from app.services.link_analysis.council_client import analyze_with_council
from app.services.link_analysis.extraction import ExtractedJobPosting
from app.services.link_analysis.review_contract import ReviewAnalysisResult
from app.services.link_analysis.single_model_client import analyze_with_single_model

settings = get_settings()


def review_job(
    posting: ExtractedJobPosting,
    heuristic_risks: list[str],
    target_persona_override: str | None,
    mode: str | None = None,
) -> ReviewAnalysisResult:
    selected_mode = (mode or settings.review_mode_default).strip().lower()
    if selected_mode == "council":
        return analyze_with_council(posting, heuristic_risks, target_persona_override)
    return analyze_with_single_model(posting, heuristic_risks, target_persona_override)
