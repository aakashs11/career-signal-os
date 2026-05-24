# Career Signal OS Task List

## Completed

1. Scaffolded full-stack monorepo (`apps/api`, `apps/web`) with local-first defaults.
2. Implemented Postgres-backed domain schema and Alembic migration.
3. Implemented 6-stage orchestrator pipeline with persisted run progress.
4. Implemented weighted scoring + dealbreaker gate + verdict tiering.
5. Implemented report generation and dashboard rendering.
6. Added Docker compose, Makefile commands, and environment templates.
7. Installed backend/frontend dependencies and resolved lint/type/test issues.
8. Upgraded frontend dependencies to remove critical/high runtime vulnerabilities.
9. Validated migration SQL generation in offline mode.
10. Added UI setup/error states, pasted-JD primary workflow, decision receipt, local dev CORS hardening, README screenshots, and updated usage docs.
11. Added persisted saved searches with API CRUD, rerun/freshness metadata, Library UI controls, and tests.
12. Added company leads for weak Reddit/news signals with promotion into real opportunities.

## Blocked in this environment

1. Live Postgres boot + migration application (`docker` binary is not present in this execution environment).

## Follow-up (next sprint)

1. Replace seed mode Stage 1-3 with search adapters (SerpAPI/LinkedIn/Wellfound/Naukri/Cutshort connectors).
2. Add source provenance model (per-field citations + confidence rollup).
3. Add automated company-signal enrichment: article or funding signal -> company -> career page -> role candidates.
4. Add authentication and role-based access if multi-user use emerges.
5. Add async worker mode for heavy crawling, saved-search scheduling, and retry queues.
6. Add export options (CSV/PDF) and saved comparison views.
