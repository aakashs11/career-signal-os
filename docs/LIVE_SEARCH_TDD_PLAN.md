# Live Search Stabilization Plan

Durable context note: for full long-running session continuity, read `docs/CAREER_SIGNAL_OS_CONTEXT.md` first and `docs/CAREER_SIGNAL_OS_LEDGER.md` second. This file is the focused live-search regression and TDD plan.

## Goal Statement

Make Career Signal OS's Library page a reliable career-discovery workspace across three surfaces:

1. Job portals and company career pages.
2. News, funding, and community signals.
3. Country-level official job portals.

The immediate goal is to make live search results actionable, visually scannable, and test-covered. A user should be able to run a live search like `AI product manager` in `Mumbai`, inspect concise results, open working source links, and save promising roles into the local opportunity queue.

## Current Product Model

- `Scan jobs` is a watcher for configured company ATS feeds. It fetches and persists jobs locally.
- `Live search` is query-specific discovery. It queries broader sources on demand and should not silently pollute the saved queue.
- The Library search box filters saved local opportunities only.
- Reddit is a weak-signal source for chatter, referrals, reputation, and early hiring clues. Reddit findings must be verified against company career pages or job posts.
- Expanded search area links are zero-cost manual launch points for LinkedIn, startup boards, HN/YC, Google-indexed ATS pages, and company career-page discovery. They are not bulk scrapers.

## Decisions

- Keep live search separate from saved-queue search.
- Add tests before changing live-search parsing and URL selection.
- Prefer direct apply/source links from live search; only fall back to share/search links when no apply link exists.
- Do not show long raw descriptions in the default result list. Use short clamped previews and put deeper details behind source pages or later detail views.
- Add a save/import action for live job results using the existing URL import flow.
- Treat Reddit and news as signal surfaces, not truth surfaces.
- Avoid LinkedIn bulk scraping as the default path because it is brittle and rate-limit heavy. Use Google Jobs/SerpAPI, JobSpy experiments, alerts, or manual capture instead.
- Open external links in the current tab inside the in-app browser and provide copy fallbacks because new-tab behavior is unreliable in this surface.

## Regression Checklist

- Live-search API returns valid URLs when apply options are present.
- Live-search API degrades cleanly when SerpAPI is missing or Reddit blocks.
- Official portal links always include source URLs and suggested query text.
- News/community signal links are always valid absolute URLs.
- UI does not render huge floating text blocks.
- UI provides an action to save a live result to the local queue.
- Browser verification covers live search rendering and save/open actions where possible.
- Expanded search area includes LinkedIn/manual source links, startup boards, ATS-index searches, and wider official European country portals.
- City searches should infer obvious countries for official portals, for example Mumbai -> India and Berlin -> Germany.

## Test Plan

- Backend unit tests for SerpAPI parsing and apply-link priority.
- Backend unit tests for missing `SERPAPI_API_KEY`.
- Backend unit tests for Reddit success and Reddit blocked fallback.
- Backend unit tests for official portal and news-signal link generation.
- Existing API extraction/source validation tests must keep passing.
- Frontend lint/build must pass.

## Next Implementation Steps

1. Add backend tests for `app.services.live_search`.
2. Refactor live-search helpers only enough to make them testable and reliable.
3. Add a lightweight `save live result` backend route or reuse import-link from the UI.
4. Compact the live-search UI and add `Save`, `Open`, and source-status affordances.
5. Verify via API and browser.
