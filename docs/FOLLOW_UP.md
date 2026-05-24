# Follow-up Checklist

## Immediate runbook (on your machine)

1. Ensure Docker Desktop is installed and running.
2. Run `cp .env.example .env`.
3. Run `make db-up` to create/start the local Postgres database (`jobfit`).
4. Run `make backend-migrate` to apply schema migrations.
5. Start API and UI:
   - `make backend-dev`
   - `make frontend-dev`
6. Open `http://localhost:3000`, create a run, and verify report generation.

## Validation checkpoints

1. API health: `GET http://localhost:8000/api/health` returns `{"status": "ok"}`.
2. First run reaches `completed` status and `100%` progress.
3. Run report is available at `GET /api/runs/{id}/report`.
4. Role list includes populated `signal` and `score` objects.

## Next integrations (after baseline)

1. Implement Stage 1 + Stage 2 connectors for real web sources.
2. Add source-attribution table for per-field citation traceability.
3. Add retry + backoff policy for external provider failures.
4. Add recurring automation that calls persisted saved searches on a weekly refresh schedule.
5. Add company-lead enrichment that checks saved lead career pages for open roles.
