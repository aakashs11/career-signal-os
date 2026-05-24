# Full Automation Backlog Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the pending backlog in verified increments, starting with persisted saved searches and then extending into company leads, source attribution, application tracking, exports, and automation hooks.

**Architecture:** Use the existing FastAPI + SQLAlchemy + Next.js patterns. Persist new user-facing workflow state in API models/schemas/routes, expose typed frontend API helpers, and keep the Library page as the primary workbench. Each increment ships with focused API/frontend regression tests and docs updates.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic/SQLite init, Pydantic, Next.js, React, TanStack Query, Vitest, pytest.

---

### Task 1: Persisted Saved Searches

**Files:**
- Create: `apps/api/app/models/saved_search.py`
- Create: `apps/api/app/schemas/saved_search.py`
- Create: `apps/api/app/api/routes/saved_searches.py`
- Create: `apps/api/tests/test_saved_searches.py`
- Modify: `apps/api/app/models/__init__.py`
- Modify: `apps/api/app/api/router.py`
- Modify: `apps/api/app/scripts/init_db.py`
- Modify: `apps/web/lib/types.ts`
- Modify: `apps/web/lib/api.ts`
- Modify: `apps/web/components/library-page.tsx`
- Modify: `apps/web/components/library-page.test.tsx`
- Modify: docs files

- [x] Write failing API tests for create/list/update/rerun timestamp behavior.
- [x] Add SavedSearch model with query/location/country/remote/max_results/source preference/freshness fields.
- [x] Add schemas and `/api/saved-searches` routes.
- [x] Wire model imports and SQLite init.
- [x] Add frontend types/API helpers.
- [x] Replace static discovery presets with persisted saved searches plus fallback seed templates.
- [x] Add tests that saved searches render, can populate the live search form, and expose freshness.
- [x] Verify API and web tests.

### Task 2: Company Leads

**Files:** API model/schema/route, live-search promotion service, Library UI lead section, tests.

- [x] Persist company leads from weak signals with source URL, source type, confidence, status, and career page URL.
- [x] Add UI to save a signal as a company lead and promote lead to opportunity once a role is found.
- [x] Verify with API/web tests.

### Task 3: Source Attribution Rollup

**Files:** source attribution model/schema/service, opportunity detail serialization, decision receipt UI.

- [ ] Add per-field citation rows linked to opportunities or analyses.
- [ ] Compute confidence rollup from field citations.
- [ ] Surface citation counts/rollup in the decision receipt.

### Task 4: Application Tracking and Exports

**Files:** application record model/schema/route additions, frontend drawer/queue views, CSV export route.

- [ ] Add target dates, last-contact date editing, and archive history preservation.
- [ ] Add CSV export for saved queue and application tracker.
- [ ] Add saved comparison view for selected opportunities.

### Task 5: Automation Hooks

**Files:** saved search rerun route, docs, optional Codex automation proposal.

- [x] Add rerun endpoint for saved searches.
- [x] Store last run counts and freshness.
- [ ] Document how to schedule weekly refresh.
