# Career Signal OS

Career Signal OS is a local-first career discovery and application decision workspace for one person.

It helps you paste or discover roles, preserve source evidence, evaluate fit, link a resume, and track the next action without turning the job search into a mass-application bot or recruiting CRM.

## Product Philosophy

Career Signal OS optimizes for decision quality over application volume.

- Apply to fewer, better roles.
- Keep source links, evidence, confidence, uncertainty, and next steps visible.
- Treat Reddit, news, funding, and community chatter as weak signals until a career page or job post verifies them.
- Avoid brittle authenticated scraping by default.
- Keep profile, opportunities, decisions, and resumes local unless you explicitly wire external services.

## Screenshots

### Applications

![Applications workspace](docs/screenshots/library.png)

### Mobile Applications

![Applications mobile layout](docs/screenshots/library-mobile.png)

### Resume Studio

![Resume Studio](docs/screenshots/resume-studio.png)

### Profile Signals

![Profile signals](docs/screenshots/profile.png)

## Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js App Router, React 19, TypeScript |
| UI | CSS custom properties, Lucide React icons, TanStack Query |
| Backend | FastAPI, Pydantic Settings, SQLAlchemy |
| Database | SQLite by default for local use; Postgres/Alembic supported |
| Job/source ingestion | HTTPX, BeautifulSoup, ATS JSON APIs, optional Playwright fallback |
| AI review | OpenAI-compatible single-model review by default; optional council bridge |
| Search | Optional SerpAPI Google Jobs; manual source links for brittle sites |
| Resume Studio | Local YAML-backed resume files with PDF generation route |
| Tests | Vitest/Testing Library for web, pytest for API |

## Main Workflows

1. **Paste a job description**
   - Use the primary form on `/library`.
   - The app creates a local opportunity and review record.
   - This is the most reliable path because the JD text is already available.

2. **Live discovery**
   - Search by role/signal, city/region, country, and remote preference.
   - Save recurring searches and rerun them from the collapsed templates panel.
   - Saved searches keep last-run freshness metadata and result counts.
   - Save weak Reddit/news signals as company leads before promoting verified roles into the queue.
   - Save only promising results into the queue.
   - Live search does not bulk-save results.

3. **Scan configured ATS sources**
   - `Scan ATS` reads public sources from `config/job_sources.yml`.
   - Current scanner support includes Ashby, Greenhouse, and Lever public endpoints.

4. **Review a saved opportunity**
   - The drawer shows a decision receipt: recommended action, confidence, top evidence, risk, and dissent.
   - Secondary details keep provenance, normalized job text, and model/council history available.

5. **Link a resume and track status**
   - Resume Studio keeps local YAML resumes separate from the application queue.
   - Opportunities can store the linked resume, next step, notes, and status.

## RAG and Knowledge Logic

This repository does not currently implement a full vector database or embeddings-backed RAG layer. The current knowledge model is deliberately more concrete:

- **Candidate profile as structured context**: strengths, priorities, dealbreakers, and preferred locations are stored in the local profile and used by fit checks.
- **Source-grounded extraction**: job pages and pasted JDs are normalized into structured role fields, risks, evidence snippets, confidence, and provenance.
- **Evidence-first review**: recommendations are expected to map back to extracted text or source metadata.
- **Decision record over chat memory**: saved opportunities, sources, application notes, linked resumes, and model outputs become the durable knowledge base.
- **Future RAG path**: once enough saved JDs, company pages, Reddit/news signals, and application notes exist, the next useful layer is a company/signal retrieval graph, not a freeform knowledge graph UI.

The practical rule is: store structured evidence first, retrieve later. Avoid adding embeddings before the app has enough high-quality local knowledge to retrieve from.

## Scraping and Source Strategy

The app intentionally avoids authenticated scraping and LinkedIn automation by default.

Preferred source order:

1. **Pasted job descriptions** for reliable single-role review.
2. **Public ATS APIs** such as Ashby, Greenhouse, and Lever.
3. **SerpAPI Google Jobs** when `SERPAPI_API_KEY` is configured.
4. **Official country portals** and public job boards.
5. **Manual launch links** for LinkedIn, Wellfound, YC, HN, Reddit, and news searches.
6. **Playwright fallback** only when simple static fetch/extraction is insufficient and the source is public.

Scraping constraints:

- No authenticated LinkedIn scraping unless explicitly accepted later.
- Weak signals must be verified against a job post or company career page.
- Bulk crawling should be source-specific, rate-limited, deduped, and explainable.
- Public links are validated before link-based analysis when possible.

## What You Need

Required:

- Node.js
- Python 3.11+
- `OPENAI_API_KEY` in `.env` for AI review

Optional:

- `SERPAPI_API_KEY` for live Google Jobs results
- `GEMINI_API_KEY` and `ANTHROPIC_API_KEY` for optional council-style review
- Docker if you prefer Postgres instead of SQLite

## Local Quickstart

1. Copy env file:

   ```bash
   cp .env.example .env
   ```

2. Add your OpenAI key:

   ```bash
   OPENAI_API_KEY=...
   ```

3. Keep the default local mode unless you need Postgres:

   ```bash
   LOCAL_DB_MODE=sqlite
   START_COUNCIL_BRIDGE=false
   ```

4. Setup dependencies and local DB:

   ```bash
   ./scripts/run_local.sh setup
   ```

5. Start the full app:

   ```bash
   ./scripts/run_local.sh dev
   ```

6. Open:

   ```text
   http://localhost:3000/
   ```

## Resume-Only Mode

Resume Studio can run without FastAPI:

```bash
cd apps/web
npm install
npm run dev
```

Open:

```text
http://localhost:3000/resume
```

Resume defaults stay under `.local/resume-library`, which is ignored by git.

## Important Routes

- `/library` - Applications, live discovery, pasted-JD review, and decision queue
- `/resume` - Resume Studio library
- `/resume/[id]` - Edit one resume
- `/settings/profile` - Candidate profile and fit signals
- `/opportunities/[id]` - Deep-link detail fallback

## Useful Commands

Frontend:

```bash
cd apps/web
npm test
npm run lint
npm run build
```

Backend:

```bash
cd apps/api
. .venv/bin/activate
pytest -q
```

## Repository Safety

Do not commit:

- `.env`
- `.local/`
- `node_modules/`
- `.venv/`
- build outputs
- `vendor/`

The repository is designed to be publishable with placeholders in `.env.example` and local data kept out of git.

## Docs

- [Product charter](docs/PRODUCT_CHARTER.md)
- [Product requirements](docs/CAREER_SIGNAL_OS_PRD.md)
- [Durable project context](docs/CAREER_SIGNAL_OS_CONTEXT.md)
- [User guide](docs/USER_GUIDE.md)
- [Council guide](docs/COUNCIL_GUIDE.md)
- [Resume Studio guide](docs/RESUME_STUDIO.md)
