# Career Signal OS Session Ledger

This is the chronological, append-oriented ledger for the long-running Career Signal OS session. It exists so future Codex turns can recover what happened after context compression. Read this together with `docs/CAREER_SIGNAL_OS_CONTEXT.md`.

## 2026-05-21 - Initial Direction

User wanted a low-cost job scraper/discovery tool connected to the Cloud CareerOps repository idea, but without constant token friction. The requested direction was quick-and-dirty, not scalable: it should work first, then later support application tracking, filters, JD checks, keyword search, and semantic search.

Important user requirements captured:

- Minimal cost.
- Broad job discovery.
- Relevant to the user's profile and target roles.
- Support AIPM, AI PM, vertical AI startups, specific industries, and city/country searches.
- Later include LinkedIn somehow, but with uncertainty around feasibility.
- Simple UI.
- Ability to track where applications are going.
- Reddit, news, funding, and hiring-signal articles matter.
- Official country portals in Europe matter.

## 2026-05-21 - Architecture Direction

Decisions:

- Split discovery into surfaces:
  - Job portals and ATS/company career pages.
  - News/funding/community signals.
  - Country-level official portals.
- Do not make LinkedIn bulk scraping the default path.
- Use public APIs, ATS feeds, SerpAPI Google Jobs, manual source links, and direct career pages first.
- Treat news and Reddit as weak signals that require verification.
- Keep `Scan jobs` and `Live search` separate:
  - `Scan jobs` persists configured ATS/company feed results.
  - `Live search` is query-specific and only saves when the user chooses `Save`.

## 2026-05-21 - Bulk ATS Scanner

Implemented configured company-board scanning.

Files:

- `config/job_sources.yml`
- `apps/api/app/services/job_sources/scanner.py`
- `apps/api/app/api/routes/opportunities.py`
- `apps/web/components/library-page.tsx`

Behavior:

- `POST /api/opportunities/scan` scans configured ATS boards.
- Supports configured sources such as Ashby, Greenhouse, and Lever.
- Dedupes and persists matched jobs as opportunities.
- UI exposes a `Scan jobs` button.

## 2026-05-21 - Library UI Redesign

Implemented a more compact Library page.

Files:

- `apps/web/components/library-page.tsx`
- `apps/web/app/globals.css`

Changes:

- Reworked Library into a scannable queue.
- Added summary strip and compact queue rows.
- Added search/filter command bar.
- Added country portals disclosure.
- Avoided showing too much raw text by default.

## 2026-05-21 - City-Aware Search Regression Fix

User reported searching `AIP in Mumbai` returned San Francisco jobs.

Files:

- `apps/api/app/services/opportunity_projection.py`

Changes:

- Location terms became hard constraints for semantic query matching.
- Added AIP/AI PM style aliasing.
- Verified `AIP Mumbai` no longer returns unrelated San Francisco rows.

## 2026-05-21 - Live Search v1

Implemented live search.

Files:

- `apps/api/app/services/live_search.py`
- `apps/api/app/schemas/opportunity.py`
- `apps/api/app/api/routes/opportunities.py`
- `apps/web/lib/api.ts`
- `apps/web/lib/types.ts`
- `apps/web/components/library-page.tsx`

Routes:

- `POST /api/opportunities/live-search`
- `POST /api/opportunities/live-search/save`

Surfaces:

- Google Jobs via SerpAPI.
- Official portal links.
- Reddit signals.
- News/community signal links.

Behavior:

- Live search consumes SerpAPI quota only when used and configured.
- Reddit may rate-limit; manual Reddit links are provided as fallback.
- `Save` imports a live result into the local opportunity queue without OpenAI cost.

## 2026-05-21 - TDD Stabilization Pass

User requested complete TDD, link fixes, text-float fixes, and durable context.

Created:

- `docs/LIVE_SEARCH_TDD_PLAN.md`
- `apps/api/tests/test_live_search.py`

Test coverage:

- SerpAPI apply-option link priority.
- Missing SerpAPI key.
- Reddit parse success.
- Reddit blocked fallback.
- Portal/news link generation.
- Full live-search aggregation.

UI fixes:

- Live-search form wraps so the submit button remains reachable.
- Long descriptions/snippets moved behind `Preview JD` and `Preview signal`.
- Result rows show compact title/company/source and actions.

Verification passed:

- `cd apps/api && .venv/bin/python -m ruff check app tests`
- `cd apps/api && .venv/bin/python -m pytest tests/test_live_search.py tests/test_health.py tests/test_source_validation.py tests/test_extraction.py`
- `cd apps/web && npm run lint`
- `cd apps/web && npm run build`

Known note:

- Build succeeds with an unrelated Turbopack/NFT tracing warning.

## 2026-05-21 - Link Reliability and Search Expansion

User still could not open links and wanted a broader search area.

Finding:

- Rendered anchors had valid absolute URLs, but `target="_blank"` was unreliable in the Codex in-app browser.

Changes:

- External links now open in the current tab instead of a new tab.
- Added `Copy URL` fallback buttons on live results and Reddit/signal rows.
- Added expanded search area links:
  - LinkedIn Jobs.
  - Wellfound.
  - YC Work at a Startup.
  - Hacker News Who is Hiring.
  - Welcome to the Jungle.
  - Google-indexed Ashby pages.
  - Google-indexed Greenhouse pages.
  - Google-indexed Lever pages.
  - broad Google company-careers searches.
  - vertical-AI startup discovery searches.
- Added more news/funding sources:
  - TechCrunch.
  - Sifted.
  - EU-Startups.
  - YourStory.
  - Inc42.
- Expanded official country portals:
  - United Kingdom.
  - Ireland.
  - Switzerland.
  - Austria.
  - Spain.
  - Portugal.
  - Italy.
  - Poland.
  - Estonia.
  - India.
- Added city-to-country inference so `Mumbai` surfaces India National Career Service and `Berlin` surfaces Germany.

Files changed:

- `apps/api/app/services/live_search.py`
- `apps/api/app/schemas/opportunity.py`
- `apps/api/tests/test_live_search.py`
- `apps/web/components/library-page.tsx`
- `apps/web/components/ui.tsx`
- `apps/web/lib/types.ts`
- `apps/web/app/globals.css`
- `docs/LIVE_SEARCH_TDD_PLAN.md`

Verification:

- Backend live-search tests passed with 8 tests.
- Ruff passed.
- Frontend lint passed.
- Frontend build passed with the known unrelated Turbopack warning.
- Browser verification showed:
  - Expanded search area renders.
  - LinkedIn/Wellfound/YC/HN links render.
  - Live-search external links have no `_blank` target.
  - Copy buttons render.
  - Mumbai official portals include EURES and India National Career Service.

## 2026-05-22 - Durable Context Request

User requested a ledger doc and context doc for the entire conversation, goal statement, project progress, and feature inventory so future compressed contexts do not lose important state.

Created:

- `docs/CAREER_SIGNAL_OS_CONTEXT.md`
- `docs/CAREER_SIGNAL_OS_LEDGER.md`

Decision:

- Future substantial turns should read `docs/CAREER_SIGNAL_OS_CONTEXT.md` first and append/update `docs/CAREER_SIGNAL_OS_LEDGER.md` when goals, decisions, architecture, or feature state changes.

## 2026-05-22 - Correct Product Name and File Names

User asked to summarize the project with the correct name and rename the durable files correctly.

Decision:

- The product name is `Career Signal OS`.
- The durable context file is `docs/CAREER_SIGNAL_OS_CONTEXT.md`.
- The durable ledger file is `docs/CAREER_SIGNAL_OS_LEDGER.md`.
- The old generic context and ledger filenames should no longer be used.

## 2026-05-22 - Personal PM PRD

User asked for a full PRD that balances personal utility against complexity.

Created:

- `docs/CAREER_SIGNAL_OS_PRD.md`

PRD decisions:

- Keep Career Signal OS as a local-first personal career decision workspace, not a recruiting CRM.
- Prioritize reliable discovery, explicit save/triage, lightweight application tracking, and low-cost source expansion.
- Use `Saved Searches` as the immediate next build recommendation because it supports recurring AIPM, vertical AI, city/country, and remote-Europe searches without adding crawler complexity.
- Treat `Company Leads` as the next major product surface after saved searches, converting news/funding/Reddit signals into companies and career-page checks.
- Keep LinkedIn as manual search links by default; avoid authenticated bulk scraping unless explicitly accepted later.

## 2026-05-22 - Professional Rename to Career Signal OS

User approved the professional name `Career Signal OS` and asked to proceed while summarizing the app's intent, philosophy, and impact.

Changes:

- Renamed durable docs to `docs/CAREER_SIGNAL_OS_CONTEXT.md`, `docs/CAREER_SIGNAL_OS_LEDGER.md`, and `docs/CAREER_SIGNAL_OS_PRD.md`.
- Updated product-facing names in README, docs, API title, report title, web metadata, and navigation brand.
- Added intent/philosophy/impact framing to README, durable context, and PRD.

Product framing:

- Intent: convert scattered job, company, funding, news, Reddit, and country-portal signals into an actionable personal opportunity pipeline.
- Philosophy: optimize for decision quality over application volume, with visible evidence, low cost, local control, and no brittle authenticated scraping by default.
- Impact: reduce wasted search time, surface better AI/product opportunities earlier, and maintain a clear application decision record.

## 2026-05-22 - Hallmark-Inspired Frontend Redesign

User asked to think like a UI/UX designer and redesign the frontend using `Nutlope/hallmark` as a reference.

Design direction:

- Genre: modern-minimal.
- Macrostructure: workbench.
- Visual thesis: paper-white research desk, graphite typography, one signal-green accent, compact operational density.
- Content plan: command header, queue metrics, live discovery workbench, source/signal sections, saved decision queue.
- Interaction thesis: saved-search preset chips, tighter hover/focus states, progressive disclosure for noisy evidence.

Changes:

- Redesigned `/library` around a `Signal desk` command center.
- Added saved-search preset chips for recurring searches.
- Reworked live discovery into a clearer source-status and result-section hierarchy.
- Updated global design tokens toward a calmer Career Signal OS visual system.
- Verified narrow in-app viewport has no horizontal overflow and preset chips update the search form.

## 2026-05-22 - Atmospheric Signal OS Frontend Pass

User said the interface still felt monotonous and asked for a more advanced, aesthetic app direction that reflects the app philosophy.

Design direction:

- Genre: atmospheric-modern operational workspace.
- Visual thesis: dark signal-routing navigation, clean paper work surfaces, green/amber signal accents, and a stronger identity system.
- Interaction thesis: lightweight motion should make source discovery feel alive without adding distraction or cost.

Changes:

- Replaced the text monogram with a code-native orbital signal logo in the app navigation.
- Replaced letter-only nav markers with vector navigation icons.
- Reworked the Library command header with a dark `Signal intake` identity panel and animated signal-constellation visual.
- Removed viewport-scaled heading CSS and negative letter spacing from the redesigned surfaces to preserve responsive polish.
- Updated durable context with the new visual thesis and UI philosophy.

## 2026-05-22 - Hallmark Skill Install and Locked Redesign System

User rejected the previous logo/design and asked to use the `Nutlope/hallmark` repo completely and add a skill.

Actions:

- Installed `Nutlope/hallmark` locally for the Codex session.
- Removed the upstream `version:` frontmatter key locally so the skill validates under Codex's skill validator.
- Validated the installed skill with `quick_validate.py`.
- Added `design.md` as the locked Hallmark design system for Career Signal OS.
- Added `.hallmark/preflight.json` and `.hallmark/log.json`.
- Replaced the `CS`/orbital logo with an abstract routing mark representing source -> verify -> save.
- Reworked `/library` toward a Hallmark atmospheric Workbench: dark carbon paper, compact evidence surfaces, signal-green accent, command-line discovery hint, and a less decorative signal map.

Important note:

- Restart Codex to make the newly installed `hallmark` skill appear in the active skill list automatically. The project-level design decisions are preserved in `design.md` and `.hallmark/`.

## 2026-05-22 - Cognitive Load Pass for Applications Page

User said the application page was too bulky, asked for better copy, icons, and asked whether an Obsidian-like graph/RAG would be useful.

Decisions:

- Applied a cognitive-load lens manually because no `cognitive scientist` skill is installed in this Codex session.
- Reduced the hero copy to one action model: search broadly, verify signals, save only useful leads.
- Added `lucide-react` and replaced homemade nav/section cues with Lucide icons.
- Added a compact signal graph to explain the product model: Search -> jobs/news/Reddit/portals -> queue.
- PM answer: a graph can be useful, but the first useful version should be a company/signal graph tied to real evidence and saved decisions. Obsidian-like freeform graph/RAG should come later, after the app has enough saved JDs, articles, Reddit posts, and company pages to retrieve from.

Verification:

- `npm run lint` passed.
- `npm run build` passed with the existing unrelated Turbopack/NFT warning.

## 2026-05-22 - Signal Graph TDD and Backend Verification

User reported that most UI components were not working well, specifically that clicking the signal graph did nothing, and asked for TDD, backend verification, context updates, and next steps.

Changes:

- Added `apps/web/components/signal-graph.tsx` as a dedicated interactive graph component with six accessible buttons: Search, Jobs, News, Reddit, Portals, and Queue.
- Added `apps/web/components/signal-graph.test.tsx` to verify the graph renders clickable controls and emits the selected workflow action.
- Replaced the static `aria-hidden` graph markup in `apps/web/components/library-page.tsx` with the interactive component.
- Wired graph actions:
  - Search focuses the live role/signal input.
  - Jobs runs the current live-search query.
  - News expands the query with funding/hiring-signal terms and runs live search.
  - Reddit expands the query with Reddit/hiring terms and runs live search.
  - Portals opens the country-portal details section.
  - Queue focuses saved-queue search.
- Added hover/active affordances for graph buttons in `apps/web/app/globals.css`.
- Added backend route tests in `apps/api/tests/test_live_search.py` for empty-query rejection and successful `/api/opportunities/live-search` serialization.

Verification:

- `cd apps/web && npm run test -- components/signal-graph.test.tsx` passed.
- `cd apps/web && npm run lint` passed.
- `cd apps/web && npm run build` passed with the known existing Turbopack/NFT warning from the resume-studio route trace.
- `cd apps/api && .venv/bin/python -m pytest tests/test_live_search.py` passed.
- `cd apps/api && .venv/bin/python -m pytest tests/test_health.py tests/test_source_validation.py tests/test_extraction.py tests/test_live_search.py` passed.
- `cd apps/api && .venv/bin/python -m ruff check app tests` passed.
- `curl http://127.0.0.1:8000/api/health` returned `{"status":"ok"}`.
- Browser verification on `http://localhost:3000/library` confirmed:
  - Graph buttons are exposed as accessible controls.
  - Search focuses the live-search input.
  - Portals opens the country-portal details section.
  - Queue focuses saved-queue search.
  - Jobs graph click hits the backend and renders live-search sections.
  - Reddit graph click changes the query to a Reddit-focused search and renders Reddit/source status.

Current next steps:

- Add persisted saved-search templates with freshness and rerun state.
- Build the company-signal pipeline: news/funding/Reddit signal -> company -> career page -> open roles.
- Add semantic search/filtering over saved roles and signals.
- Continue replacing vague or decorative UI with tested controls tied to backend behavior.

## 2026-05-22 - Hallmark Typography and Readability Pass

User reported that the page lacked readable hierarchy because all fonts looked the same, the live-search page felt huge, and the overall surface did not feel professional.

Design decision:

- Preserve the dark atmospheric Workbench system, but stop using one sans face for every role.
- Use a three-layer type system: `Space Grotesk` for headings/titles, `Inter` for readable body text, and `JetBrains Mono` only for labels/status/counts.
- Reduce visual volume instead of adding more decoration.

Changes:

- Updated `apps/web/app/globals.css` font imports and root font tokens.
- Updated `design.md` so future Hallmark runs preserve the differentiated typography system.
- Reduced the Library command header size and padding.
- Reduced graph, metric, live-search, result-row, portal-row, badge, and button sizing.
- Lowered supporting-copy font weight in live rows and signal rows so descriptions no longer compete with titles.
- Kept source status and counts as compact mono operational metadata.

Verification:

- `cd apps/web && npm run lint` passed.
- `cd apps/web && npm run build` passed with the known existing Turbopack/NFT warning from the resume-studio route trace.
- Browser verification on `http://localhost:3000/library` confirmed:
  - Page heading uses `Space Grotesk` at about 41px on the current viewport.
  - Body copy uses `Inter` at 15px regular weight.
  - Form labels and source status use `JetBrains Mono` at compact metadata sizes.
  - Live result row descriptions use regular weight while row titles remain display-weight.
  - Result rows are compact, around 53px for the first signal-link row.
  - No horizontal overflow.

Note:

- Browser screenshot capture timed out in the browser bridge, but DOM/computed-style verification completed successfully.

## 2026-05-22 - Job Result Row Cognitive Load Pass

User reported that even after the typography pass, scanning job portal results still required too much effort because company, job title, and location were visually too similar. User also noted the scheme felt like only two colors.

Design decision:

- Use color as semantic metadata, not decoration.
- Keep the job title as the primary white display element.
- Encode company, location, source, and freshness into separate visual channels so the user can scan rows without parsing slash-delimited text.

Changes:

- Updated `apps/web/components/library-page.tsx` live job rows:
  - Added icon-backed company, freshness, location, and source elements.
  - Replaced the combined `location / source / age` sentence with explicit metadata chips.
- Updated `apps/web/app/globals.css`:
  - Added `--meta-company`, `--meta-location`, and `--meta-source` token aliases.
  - Company uses warm amber, location uses restrained blue, source uses signal green, age remains muted.
  - Job row actions now render as a compact horizontal group on desktop.
- Updated `design.md` with the metadata color semantics so future Hallmark passes preserve the scheme.

Verification:

- `cd apps/web && npm run lint` passed.
- `cd apps/web && npm run build` passed with the known existing Turbopack/NFT warning.
- `cd apps/web && npm run test -- components/signal-graph.test.tsx` passed.
- Browser verification confirmed:
  - Company, location, source, title, and actions render as separate elements.
  - Company, location, and source have distinct computed colors.
  - Actions render as `display: flex`.
  - No horizontal overflow.

## 2026-05-23 - Cross-Page Cognitive Load Pass

User reported that every page still carried too much cognitive load and felt confusing.

Design decision:

- Treat cognitive load as an app-shell problem, not only a Library page problem.
- Keep the Hallmark atmospheric Workbench, but make it calmer: fewer visual weights, smaller headers, lighter panels, quieter tabs, and progressive disclosure for secondary material.
- Each page should expose one primary task first, with advanced/contextual material below or collapsed.

Changes:

- Updated shared shell styles in `apps/web/app/globals.css`:
  - Reduced app padding, page gaps, panel padding, border radius, and shadow intensity.
  - Reduced shared `SectionIntro` title scale and copy size.
  - Converted tabs into compact segmented controls.
  - Made labels small mono metadata across forms.
  - Made list rows quieter and less card-heavy.
  - Reduced summary-card visual weight.
- Updated page copy:
  - Resume library: `Pick a resume`.
  - Scans: `Run broad scans`.
  - Profile: `Profile signals`.
  - Opportunity workspace header now uses the role title, with company/location in supporting copy instead of one long title.
- Added progressive disclosure:
  - Profile page now keeps `Fit inputs` open and moves `Constraints` into a collapsed section.
  - Scans page moves generated report into an app-styled disclosure.
- Reduced the Library command heading from about 41px to about 32px on the current viewport so it matches the calmer cross-page scale.

Verification:

- `cd apps/web && npm run lint` passed.
- `cd apps/web && npm run build` passed with the known existing Turbopack/NFT warning.
- `cd apps/web && npm run test -- components/signal-graph.test.tsx` passed.
- Browser route pass on `/library`, `/resume`, `/scans`, and `/settings/profile` confirmed:
  - No horizontal overflow.
  - Page headings are now roughly 30-32px on the current viewport.
  - Profile constraints are collapsed by default while fit inputs remain open.
  - Resume and scans first viewports are materially less button-heavy.

## 2026-05-23 - Library Information Architecture Simplification

User shared a screenshot showing that the Library still felt confusing: the page had a compact style, but the first viewport still exposed too many concepts at once, including metrics, workflow graph, live discovery, queue filters, country portals, add role, and queue state.

Design/PM/cognitive decision:

- The Library page should optimize for one primary job first: run live discovery and save useful leads.
- Metrics and graph are useful, but they should not compete with search.
- Secondary tools should be available without becoming first-viewport obligations.

Changes:

- Updated `apps/web/components/library-page.tsx`:
  - Removed the separate metrics strip from the top of the page.
  - Removed the large always-visible signal graph panel from above live search.
  - Kept the compact header and moved `Scan ATS` into the header action area.
  - Grouped workflow shortcuts, saved queue search/filter controls, country portals, and add-role forms inside one collapsed `More tools` disclosure.
  - Moved queue summary metrics into compact chips beside the `Decision queue` header.
- Updated `apps/web/app/globals.css`:
  - Added styling for `secondary-tools`, secondary tool section headings, and queue summary chips.
  - Made the workflow graph smaller when it is opened inside More tools.
  - Added explicit closed-state hiding for `details` contents because the in-app browser exposed native details content in visible-DOM checks even when closed.
- Updated `design.md` with the Applications page IA rule: compact header -> Live Discovery -> optional More Tools -> Decision Queue.

Verification:

- `cd apps/web && npm run lint` passed.
- `cd apps/web && npm run build` passed with the known existing Turbopack/NFT warning.
- `cd apps/web && npm run test -- components/signal-graph.test.tsx` passed.
- Browser verification on `/library` confirmed:
  - `More tools` is closed by default.
  - Graph buttons and saved queue search are not visible while `More tools` is closed.
  - First viewport visible buttons are reduced to `Scan ATS`, search presets, and `Live search`.
  - Opening `More tools` reveals workflow shortcuts, queue filters, and portals.
  - No horizontal overflow.

## 2026-05-23 - Library First-Viewport Noise Reduction

User asked to continue from the ledger/context/PRD and reduce cognitive load without more intervention.

Design/PM/cognitive decision:

- The first viewport should not show saved-search templates as six competing actions.
- Templates are useful recall aids, but the user should first see the actual search fields and the single primary action.
- Native `<details>` was not deterministic enough across browser/testing checks, so the Library should use explicit button-driven disclosures for important collapsed regions.

Changes:

- Added `apps/web/components/library-page.test.tsx`:
  - Verifies saved templates are hidden until `Templates` is opened.
  - Verifies workflow shortcuts, saved queue search, country portals, and add-role controls are hidden until `More tools` is opened.
- Added `apps/web/vitest.config.ts` so Vitest resolves the app's `@/` imports for full component tests.
- Updated `apps/web/components/library-page.tsx`:
  - Moved saved-search presets behind a compact `Templates` disclosure.
  - Converted `More tools` from native details to a deterministic button-driven disclosure.
  - Auto-opens `More tools` after an ATS scan completes so scan results are not hidden.
- Updated `apps/web/app/globals.css`:
  - Added shared disclosure-trigger styling.
  - Removed now-unused top metrics styling and stale responsive references.

Verification:

- Red test first failed because `AIPM Mumbai` was visible on initial render.
- `cd apps/web && npm run test -- components/library-page.test.tsx` passed.
- `cd apps/web && npm run test -- components/signal-graph.test.tsx components/library-page.test.tsx` passed.
- `cd apps/web && npm run lint` passed.
- `cd apps/web && npm run build` passed with the known existing Turbopack/NFT warning.

## 2026-05-23 - Live Search Result Depth Fix

User reported that the app does not allow more than 10 jobs and asked what remains.

Diagnosis:

- Saved local opportunity listing was already requesting `page_size=100` from the frontend.
- The 10-job limit was coming from Google Jobs via SerpAPI: the API returns up to 10 jobs per page.
- SerpAPI exposes `serpapi_pagination.next_page_token` to retrieve additional Google Jobs pages.

Product decision:

- Allow more than 10 jobs, but make depth explicit because every extra page can consume another SerpAPI request/quota unit.
- Keep the default at 20 jobs as a pragmatic balance between usefulness and cost.

Changes:

- Updated `apps/api/app/services/live_search.py`:
  - Added `max_results` to `LiveSearchQuery`.
  - Added Google Jobs pagination using `serpapi_pagination.next_page_token`.
  - Caps Google Jobs depth at 50 results / 5 SerpAPI requests.
  - Source status now reports how many SerpAPI requests were used.
- Updated `apps/api/app/schemas/opportunity.py` and `apps/api/app/api/routes/opportunities.py`:
  - Added `max_results` to the live-search request with bounds from 10 to 50.
- Updated `apps/web/lib/api.ts` and `apps/web/components/library-page.tsx`:
  - Added `max_results` to the live-search payload.
  - Added a compact `Depth` selector with 10, 20, 30, and 50 jobs.
- Updated `apps/web/app/globals.css` so the extra selector does not cause horizontal overflow.

Verification:

- Red test first failed because `_search_google_jobs` did not accept `max_results`.
- `cd apps/api && .venv/bin/python -m pytest tests/test_live_search.py -q` passed with 11 tests.
- `cd apps/api && .venv/bin/python -m ruff check app tests` passed.
- `cd apps/web && npm run test -- components/library-page.test.tsx components/signal-graph.test.tsx` passed.
- `cd apps/web && npm run lint` passed.
- `cd apps/web && npm run build` passed with the known existing Turbopack/NFT warning.
- Browser verification on `/library` confirmed:
  - `Depth` is visible.
  - Options are 10, 20, 30, and 50 jobs.
  - Default is 20 jobs.
  - No horizontal overflow.

## 2026-05-23 - GitHub Publish Readiness Pass

User asked for a survivable summary, next steps, GitHub upload readiness, no secrets, professional structure, and no code bloat.

Decisions:

- Treat the current state as a first private GitHub publish, not a public product launch.
- Keep local-only data out of git: credentials, SQLite database, resume data, generated indexes, dependency installs, build outputs, and optional vendored checkouts.
- Keep optional council functionality in source, but do not commit the `vendor/llmcouncil` checkout.
- Remove unused generated design PNGs from the publishable set.

Changes:

- Hardened `.gitignore`:
  - Ignores `.env`, `.local/`, `.venv/`, `node_modules/`, `.next/`, `.ruff_cache/`, Python `*.egg-info/`, and `vendor/`.
- Updated `.env.example`:
  - Replaced personal absolute resume paths with `.local/resume-library` defaults.
- Updated source defaults:
  - `apps/api/app/core/config.py` now uses portable resume defaults.
  - `apps/web/app/api/resume-studio/_lib/repository.ts` now defaults to the repo-local `.local/resume-library`.
- Added `SECURITY.md`.
- Added `.github/workflows/ci.yml` for backend and frontend verification.
- Removed stray empty file `scripts/run_local.sh dev`.
- Removed unused generated PNG design artifacts from `docs/`.
- Updated README with explicit repository safety guidance.

Secret/bloat audit:

- Confirmed the real `.env` contains live provider keys and is ignored.
- Confirmed `.local/jobfit.db`, dependency folders, build outputs, and `vendor/llmcouncil` are ignored.
- Ran a coarse secret scan across publishable files for provider-key patterns and personal absolute paths; no matches remained.
- Publishable files are source/docs/config only; largest file is `apps/web/package-lock.json`.

Verification:

- `cd apps/api && .venv/bin/python -m ruff check app tests` passed.
- `cd apps/api && .venv/bin/python -m pytest tests/test_live_search.py tests/test_health.py tests/test_source_validation.py tests/test_extraction.py -q` passed with 17 tests.
- `cd apps/web && npm run test -- components/signal-graph.test.tsx components/library-page.test.tsx` passed with 3 tests.
- `cd apps/web && npm run lint` passed.
- `cd apps/web && npm run build` passed with the known existing Turbopack/NFT warning.
