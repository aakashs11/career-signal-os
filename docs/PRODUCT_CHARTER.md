# Career Signal OS v1 Product Charter

## Summary
Career Signal OS v1 is a local-first, explainable decision-support copilot for one high-agency candidate making high-stakes career decisions. It is not a job-board clone and not an application spray tool. Its job is to reduce decision error: avoid bad-fit roles, surface strong-fit roles, explain why, expose uncertainty, and show adjacent personas when the exact role is not the best framing.

## Product scope
- Primary audience: one deeply profiled candidate using the system repeatedly over time.
- Primary job-to-be-done: improve job-selection quality, not maximize application count.
- Primary workflows:
  - `Analyze a job link`: ingest one public ATS or careers URL and return fit, blockers, personas, evidence, confidence, disagreement, and a recommended action.
  - `Batch market scan`: discover, enrich, score, and rank a broader market of roles.
- Primary outputs:
  - fit verdict
  - why fit / why not
  - blocking risks
  - adjacent personas
  - confidence + disagreement
  - recommended next action
- Non-goals:
  - automated one-click applying
  - authenticated scraping or LinkedIn automation behind login
  - recruiter / multi-candidate workflow
  - single-model black-box decisioning

## Philosophy
- The app is a decision instrument, not a content generator.
- The system should help the user think better, not think less.
- Every recommendation must be inspectable.
- Uncertainty is a product feature, not an implementation detail.
- Speed matters, but trust calibration matters more.
- The interface should feel like a rigorous career strategist with evidence, not an opaque AI matcher.

## North-star statement
Help one ambitious candidate make fewer bad applications and better career bets by combining structured evidence, domain-aware scoring, and multi-model deliberation.

## Guiding principles
- `Decision quality over throughput`
  - Optimize for fewer, better actions.
- `Explainability before persuasion`
  - Never show a score without rationale, evidence, and confidence.
- `Human-legible process`
  - Always show what stage the system is in, what it has found, and what remains uncertain.
- `Disagreement-aware AI`
  - Final judgments come from a council, not a single model.
- `Evidence over vibes`
  - Extracted fields, blocker cues, and conclusions must map back to source text.
- `Reframing is part of the product`
  - If the exact role is weak, show which nearby persona could make it viable.
- `Graceful degradation`
  - If extraction confidence is weak or council disagreement is high, the UI must say so and reduce decisiveness.
- `Local-first trust`
  - User data and deliberation history stay local by default.

## Research grounding
- Human-AI systems are more trusted when they expose mental models, uncertainty, feedback, and control.
- Job-search UX quality is strongly tied to clarity, findability, responsiveness, and ease of learning what the system helps the user do.
- Recent job-search research suggests current tools under-support structured comparison and career decision-making.
- Multi-model deliberation is useful when it surfaces dissent and reduces correlated failure, not when it manufactures fake certainty.

## Source references
- [Google PAIR Guidebook](https://pair.withgoogle.com/guidebook-v2/)
- [Nielsen Norman heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)
- [MeasuringU on job-search UX](https://measuringu.com/ux-jobsearching/)
- [JobViz paper](https://arxiv.org/abs/2408.01989)
- [llm-council docs](https://llm-council.dev/)

## UX requirements
- A first-time user should be able to explain what the app does within 30 seconds.
- A running analysis should always show current stage, percent complete, elapsed progress, and current note.
- A completed result must always answer:
  - Is this role worth pursuing?
  - Why?
  - What are the biggest risks?
  - If not this role, what nearby persona should I target?
- No recommendation should appear without confidence and evidence.

## Technical principles
- Keep ingestion, deliberation, scoring, and rendering as separate modules.
- Treat Playwright as a fallback worker, not the default path.
- Keep `llm-council` integration external over HTTP for a clean boundary.
- Persist normalized job postings, evidence, ballots, and aggregated outcomes separately.
- Favor idempotent, replayable analyses so runs can be retried safely.
- Default to async processing for link analysis and future batch crawling.
