# Career Signal OS

Career Signal OS is a local-first career discovery and application decision workspace for one person.

It helps you find roles, interpret hiring signals, save opportunities, evaluate fit, and track applications without becoming a mass-application bot or recruiting CRM.

## Intent, Philosophy, Impact

Intent: turn scattered career signals from job boards, company career pages, news, funding announcements, Reddit, and official country portals into a focused personal opportunity pipeline.

Philosophy: optimize for decision quality over application volume. The app should help you apply to fewer, better roles by preserving evidence, uncertainty, source links, and next steps.

Impact: reduce wasted search time, catch promising companies earlier, avoid irrelevant applications, and maintain a clear record of where each opportunity stands.

The main flow is:
- discover roles and signals
- save promising opportunities
- review the fit
- link your existing resume when relevant
- track the next step locally

## What you need
- `OPENAI_API_KEY` for job-description review.

Optional:
- `SERPAPI_API_KEY` for live Google Jobs results beyond manual source links.
- `GEMINI_API_KEY`
- `ANTHROPIC_API_KEY`

## Main routes
- `/library` - Applications queue
- `/resume` - Resume Studio
- `/resume/[id]` - Edit one resume
- `/settings/profile` - Candidate profile
- `/opportunities/[id]` - Fallback deep-link detail page

## Important docs
- Durable project context: [docs/CAREER_SIGNAL_OS_CONTEXT.md](docs/CAREER_SIGNAL_OS_CONTEXT.md)
- Long-running session ledger: [docs/CAREER_SIGNAL_OS_LEDGER.md](docs/CAREER_SIGNAL_OS_LEDGER.md)
- Product requirements: [docs/CAREER_SIGNAL_OS_PRD.md](docs/CAREER_SIGNAL_OS_PRD.md)
- User guide: [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- Council guide: [docs/COUNCIL_GUIDE.md](docs/COUNCIL_GUIDE.md)
- Resume Studio guide: [docs/RESUME_STUDIO.md](docs/RESUME_STUDIO.md)

## Local quickstart
1. Copy env file:
   - `cp .env.example .env`
2. Add your OpenAI key:
   - set `OPENAI_API_KEY` in `.env`
3. Leave these defaults for simple local use:
   - `LOCAL_DB_MODE=sqlite`
   - `START_COUNCIL_BRIDGE=false`
4. If needed, confirm resume paths. Defaults stay inside `.local/resume-library`.
5. Run setup:
   - `./scripts/run_local.sh setup`
6. Start the app:
   - `./scripts/run_local.sh dev`
7. Open:
   - `http://localhost:3000/`

## Optional advanced mode
Only if you want multi-model second opinions later:
- set `START_COUNCIL_BRIDGE=true`
- set `REVIEW_MODE_DEFAULT=council`
- optionally add `GEMINI_API_KEY` and `ANTHROPIC_API_KEY`
- clone/build the optional council package into `vendor/llmcouncil`; `vendor/` is intentionally ignored so dependency checkouts do not bloat the repository.

## Repository safety
- Do not commit `.env`, `.local/`, `node_modules/`, `.venv/`, build outputs, or `vendor/`.
- `.env.example` contains placeholders only.
- Run the verification commands in `docs/CAREER_SIGNAL_OS_CONTEXT.md` before publishing changes.

## Resume-only mode
If you only want Resume Studio:

1. `cd apps/web`
2. `npm install`
3. `npm run dev`
4. Open `http://localhost:3000/resume`

## Notes
- The main queue is optimized for pasted job descriptions.
- Public job-link import still exists, but it is a secondary path.
- Synthetic scan links are not part of the default applications queue.
- Resume files stay local and YAML-backed.
- `llm-council` exists in the repo, but it is optional advanced functionality. The default pasted-link review flow uses a single model.
- The default local database is SQLite so you do not need to manage Postgres.

## Local utilities
- Revalidate older manual links:
  - `cd apps/api && . .venv/bin/activate && python -m app.scripts.backfill_source_validation`
