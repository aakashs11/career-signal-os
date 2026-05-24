# Career Signal OS Durable Context

Last updated: 2026-05-23

This document is the continuity anchor for long-running Codex sessions. Read this first after context compression, then read `docs/CAREER_SIGNAL_OS_LEDGER.md` for the chronological record, `docs/CAREER_SIGNAL_OS_PRD.md` for product requirements, and `docs/LIVE_SEARCH_TDD_PLAN.md` for the focused live-search test plan.

## Project Summary

Career Signal OS is a local-first career discovery and application decision workspace for one person. It combines saved opportunity tracking, quick job ingestion, live discovery across job/search/news/community surfaces, and fit-oriented review so the user can make better application decisions without paying for a heavy recruiting stack or building a fragile mass-scraper.

## Intent, Philosophy, Impact

Intent: convert scattered career signals into an actionable personal pipeline. Career Signal OS should connect job posts, company career pages, country portals, funding/news articles, Reddit/community signals, and saved application state into one decision surface.

Philosophy: decision quality over application volume. The product should preserve source evidence, uncertainty, and user control rather than pushing opaque scores or automated applications. It should be broad enough to discover early signals, but disciplined enough that only explicitly saved opportunities enter the queue.

Impact: help the user discover relevant AI/product opportunities earlier, avoid irrelevant applications, reduce manual search overhead, and maintain a clear record of where each opportunity stands.

## Goal Statement

Build a quick-and-dirty but useful local career-discovery and application-tracking app for one person. It should help the user find relevant roles, understand whether they are worth applying to, save promising opportunities, and track application progress. It should prioritize low cost, practical reliability, and breadth of discovery over scalability.

The target roles include:

- AI Product Manager / AIPM roles.
- Product roles around vertical AI, LLM platforms, agent workflows, AI infrastructure, and AI-enabled operations.
- Roles in specific industries and startup ecosystems.
- Roles across India and Europe, especially city/country searches such as Mumbai, Berlin, Norway, Germany, and broader European markets.

## Product Model

Career Signal OS is not meant to be a mass-application bot or a generic job board clone. It is a local-first career decision workspace:

- `Scan jobs` fetches configured company ATS boards and persists matched roles into the local opportunity queue.
- `Live search` performs query-specific discovery on demand across broader surfaces and does not automatically pollute the saved queue.
- `Save` imports a live-search job result into the local opportunity queue.
- The Library search box filters saved local opportunities only.
- Reddit, news, funding articles, and community posts are weak signals. They are useful for finding companies and hiring intent, but must be verified against career pages or job posts.
- LinkedIn bulk scraping is not the default because it is brittle, authenticated, rate-limit heavy, and likely to break. Prefer manual LinkedIn search links, Google Jobs/SerpAPI, JobSpy experiments, alerts, and direct career-page discovery.

## Current User Priorities

- Keep cost minimal.
- Avoid requiring intervention during implementation unless truly blocked.
- Use TDD for regressions and validate in the browser.
- Fix visible UI regressions quickly: broken links, text overflow/floating, vague results, and too much raw text.
- Expand the search area beyond generic job portals.
- Include Reddit as a signal source.
- Include country-level official job portals, especially across Europe and India.
- Support semantic/broad searches such as `AIPM`, `vertical AI`, `agent workflows`, and specific industries.
- Maintain durable docs so context compression does not lose project memory.

## Implemented Features

### Opportunity Queue

- Main Library page at `http://localhost:3000/library`.
- Saved opportunity list with queue stages, source filtering, search filtering, fit/scan score display, and drawer-based detail review.
- Manual job-description import.
- Public job-link import.
- `Save` from live search into the opportunity queue.

### ATS Scan

- Configured sources live in `config/job_sources.yml`.
- Scanner service: `apps/api/app/services/job_sources/scanner.py`.
- API route: `POST /api/opportunities/scan`.
- Supports configured company boards using common ATS surfaces such as Ashby, Greenhouse, and Lever.
- Scan results are persisted into local opportunities.

### Live Search

- Backend service: `apps/api/app/services/live_search.py`.
- API route: `POST /api/opportunities/live-search`.
- Save route: `POST /api/opportunities/live-search/save`.
- Frontend: `apps/web/components/library-page.tsx`.
- Signal graph component: `apps/web/components/signal-graph.tsx`.
- Types: `apps/web/lib/types.ts`.
- API client: `apps/web/lib/api.ts`.

Current live-search surfaces:

- Google Jobs through SerpAPI when `SERPAPI_API_KEY` is configured.
- Official country portals.
- Reddit search and subreddit links.
- News/funding/community links.
- Expanded source links for LinkedIn Jobs, Wellfound, YC Work at a Startup, HN Who is Hiring, Welcome to the Jungle, Google-indexed Ashby/Greenhouse/Lever pages, and broad company-careers discovery.

Current live-search depth:

- Google Jobs uses SerpAPI pagination through `serpapi_pagination.next_page_token`.
- SerpAPI returns up to 10 Google Jobs results per request/page.
- The Library UI exposes a `Depth` selector with 10, 20, 30, and 50 jobs.
- Default depth is 20 jobs. Each additional page can consume another SerpAPI request/quota unit.

Current link behavior:

- External job/source links open in a new tab with `noopener noreferrer` so returning to the app does not lose local UI state.
- Live results and signals include `Copy URL` fallback buttons.
- The signal graph is now interactive:
  - `Search` scrolls to the live-search form and focuses the role/signal input.
  - `Jobs` runs the current live-search query.
  - `News` adds funding/hiring-signal terms and runs live search.
  - `Reddit` adds Reddit/hiring terms and runs live search.
  - `Portals` opens and scrolls to the country-portal section.
  - `Queue` scrolls to saved opportunities and focuses saved-queue search.

### Country Portals

Current official portal coverage includes:

- Europe-wide: EURES, European Online Job Days.
- Norway: Arbeidsplassen, NAV job feed.
- Germany: Make it in Germany, Federal Employment Agency.
- Sweden: Platsbanken, APIs/open data.
- Denmark: Workindenmark, Jobnet.
- Finland: Job Market Finland, Work in Finland.
- France: France Travail, public API reference.
- Netherlands: werk.nl.
- United Kingdom: Find a job.
- Ireland: JobsIreland.
- Switzerland: Job-Room.
- Austria: AMS eJob-Room.
- Spain: Empleate.
- Portugal: IEFP.
- Italy: Cliclavoro.
- Poland: Praca.gov.pl.
- Estonia: Tootukassa.
- India: National Career Service.

The live-search backend includes lightweight city-to-country inference, for example:

- Mumbai -> India.
- Berlin -> Germany.
- Oslo -> Norway.
- London -> United Kingdom.
- Dublin -> Ireland.

### Semantic Search Fixes

- Saved opportunity search now treats location words as hard constraints for common cities/countries, preventing queries like `AIP Mumbai` from returning unrelated San Francisco results.
- `AIP` is treated as an alias for AI PM style queries.

### UI/UX State

- Library page has been redesigned into a Hallmark-inspired signal desk.
- Current visual thesis: Hallmark-governed atmospheric Workbench, dark carbon paper, compact evidence surfaces, signal-green as the primary accent, and amber only as a small status marker.
- The app now has a locked `design.md` at the project root and `.hallmark/preflight.json` / `.hallmark/log.json` so future design passes do not improvise a new system.
- Current typography hierarchy:
  - `Space Grotesk` for page, section, and row titles.
  - `Inter` for readable body copy and descriptions.
  - `JetBrains Mono` only for labels, counts, source status, and compact operational metadata.
- Current job-result row hierarchy:
  - Company is a warm amber mono identity label.
  - Role title remains the primary white display element.
  - Location is a restrained blue metadata chip.
  - Source is a signal-green metadata chip.
  - Freshness/age is muted mono metadata.
- Hallmark design guidance is captured in `design.md` and `.hallmark/`; local Codex skill installation paths are intentionally not required for repository use.
- The app logo is a code-native abstract routing mark, not a `CS` monogram. It represents source -> verify -> save rather than decoration.
- UI philosophy for the next passes: the product should feel like a personal intelligence console, while preserving utility, low-cost scanning controls, clear evidence, and fast saved-queue decisions.
- Latest application-page direction: reduce working-memory load by shortening copy, using Lucide icons for recognition cues, and adding a compact signal graph that separates discovery sources from saved decisions.
- Product/PM stance on graph/RAG: build a concrete company/signal graph first. An Obsidian-like freeform graph or graph-RAG layer is later-stage unless there is enough saved JDs/articles/Reddit evidence to retrieve from.
- Live search form wraps correctly so the submit button remains reachable.
- Saved-search templates populate recurring target searches such as AIPM Mumbai, vertical AI India, and agents Europe, but they stay behind a compact `Templates` disclosure until needed.
- Long JDs and signal snippets are hidden behind `Preview JD` / `Preview signal`.
- Results are compact rows with `Save`, `Open`, and `Copy URL` actions.
- Relevant country portals are visible in an expandable section.
- Latest readability pass reduced oversized command/header typography, compacted graph/live-search/result rows, and lowered supporting-copy font weight so the page no longer reads as one uniformly bold type block.
- Latest cognitive-load row pass replaced slash-delimited job metadata with distinct company/title/location/source/freshness channels and made row actions horizontal on desktop.
- Latest cross-page cognitive-load pass:
  - Reduced global panel weight, radius, shadows, spacing, and oversized page headers.
  - Made tabs compact segmented controls instead of visually loud pills.
  - Standardized form labels as small mono metadata.
  - Shortened explanatory page titles on Resume, Scans, Profile, and Opportunity pages.
  - Moved scan reports and profile constraints into app-styled disclosure sections.
  - Kept the first viewport focused on one primary task per page.
- Latest Library IA pass:
  - Applications page now follows `compact header -> Live Discovery -> More tools -> Decision Queue`.
  - Large metrics and graph no longer sit between the user and live search.
  - Workflow graph, saved-queue filters, country portals, and manual add are grouped under one collapsed `More tools` disclosure.
  - Search templates are now also collapsed by default so the first viewport centers the role, location, country, remote toggle, and `Live search`.
  - Queue metrics moved into the queue header as compact chips.
  - Library secondary areas now use explicit button-driven disclosures whose contents are not mounted until opened.
- Latest decision-workflow pass:
  - Applications page now leads with the pasted job-description review workflow before live discovery.
  - API failures render setup callouts instead of silent empty queues or blank profile screens.
  - Resume Studio has first-use guidance for missing local YAML resumes.
  - Opportunity drawer now includes a decision receipt with recommended action, confidence, top evidence, primary risk, and dissent before secondary details.
  - Local development CORS includes common Next.js ports `3000` and `3001`.
  - Repository README now includes screenshots, stack, RAG/knowledge logic, and scraping/source strategy.
- Latest saved-search pass:
  - Added persisted saved searches with create/list/update and rerun endpoints.
  - Library templates now load saved searches, keep seed templates as fallback, and can save the current live-search draft.
  - Saved-search reruns update last-run time, status, run count, and result count while returning live results to the UI.
- Latest company-lead pass:
  - Added persisted company leads for weak Reddit/news/community signals.
  - Library live-search signal rows can save a lead without creating an opportunity prematurely.
  - Company leads can be promoted into opportunities once a real role title and URL are available.

## Current Technical Shape

- Monorepo with backend in `apps/api` and frontend in `apps/web`.
- Backend: FastAPI, SQLAlchemy, Alembic, SQLite local mode by default.
- Frontend: Next.js app router.
- Local DB path in current work has been `.local/jobfit.db`.
- Default app URL: `http://localhost:3000/library`.
- API URL: `http://127.0.0.1:8000`.
- API server is often run with:
  - `cd apps/api && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
- Web server is often run on port `3000`.

## Test Commands

Use these before claiming a related change is done:

```bash
cd apps/api && .venv/bin/python -m ruff check app tests
cd apps/api && .venv/bin/python -m pytest tests/test_company_leads.py tests/test_saved_searches.py tests/test_live_search.py tests/test_health.py tests/test_source_validation.py tests/test_extraction.py
cd apps/web && npm run test -- components/signal-graph.test.tsx
cd apps/web && npm run test -- components/library-page.test.tsx
cd apps/web && npm run lint
cd apps/web && npm run build
```

For quick live-search-only backend verification:

```bash
cd apps/api && .venv/bin/python -m pytest tests/test_live_search.py
```

Known build note:

- `npm run build` currently succeeds but emits an existing Turbopack/NFT warning related to `next.config.ts` and resume-studio route tracing. This warning predates the live-search work and has not blocked builds.

## Cost and Scraping Decisions

- Avoid authenticated scraping by default.
- Avoid LinkedIn automation/bulk scraping unless the user explicitly accepts brittleness and account risk.
- Prefer official APIs, public ATS JSON endpoints, SerpAPI Google Jobs, direct company career pages, and manual source links.
- Treat JobSpy as a candidate integration/experiment, not yet the core production dependency.
- Bulk scraping should be constrained by source-specific behavior, rate limits, dedupe, and clear filters. The current quick-and-dirty implementation uses live search plus configured ATS scans.

## Known Gaps

- Live search is broad but still partly manual for non-SerpAPI sources.
- SerpAPI can now fetch more than 10 Google Jobs results, but source breadth still depends on configured APIs and manual source links.
- Reddit fetch may rate-limit; manual Reddit links are the fallback.
- Saved searches persist and rerun on demand, but they are not scheduled automatically yet.
- News/funding/community signals can now be saved as company leads, but company/career-page enrichment is still manual.
- No full semantic vector search or embeddings-backed matching has been implemented yet.
- No full application tracker workflow polish beyond queue status/notes/drawer basics.
- LinkedIn is surfaced as a manual search link, not scraped.
- JobSpy has been reviewed conceptually but not deeply integrated.
- The graph is a workflow launcher, not a persisted graph database. A company/signal graph should come after company-lead extraction is reliable.
- Repository publish readiness pass completed:
  - `.env`, `.local/`, dependency folders, build outputs, generated package metadata, and `vendor/` are ignored.
  - Real local secrets remain only in ignored `.env`.
  - `.env.example` uses placeholders and portable `.local/resume-library` defaults.
  - Personal absolute paths were removed from source defaults and public docs.
  - CI workflow and `SECURITY.md` were added.

## Near-Term Priorities

1. Add stronger semantic search/filtering for saved roles, industries, cities, and user-specific keywords.
2. Automate the company-signal enrichment path: saved lead -> company page -> career page -> open roles.
3. Add scheduled automation for saved-search refreshes.
4. Add better application tracking fields and views.
5. Improve live-search source quality beyond Google Jobs, especially official portals, ATS pages, Reddit, and news.
6. Evaluate JobSpy integration for sources it can handle cheaply and legally enough for local use.
7. Add a concrete company/signal graph only after company-lead extraction is reliable.

## Continuity Rule

At the start of future substantial work, reference this file, `docs/CAREER_SIGNAL_OS_PRD.md`, and `docs/CAREER_SIGNAL_OS_LEDGER.md`. If decisions change, update both the context summary and ledger before finishing.
