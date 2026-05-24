# Career Signal OS PRD

Last updated: 2026-05-22

## 1. Product Summary

Career Signal OS is a local-first career discovery and application decision workspace for one high-agency candidate. It helps the user discover relevant roles, inspect weak and strong hiring signals, save promising opportunities, evaluate fit, and track applications without turning into a full recruiting CRM or fragile mass-scraping system.

The product should stay quick, personal, and low-cost. It should feel like a practical career research desk: broad enough to find interesting opportunities, disciplined enough to avoid noise, and simple enough to use daily.

### Intent

Create a personal operating system for career decisions. The app should collect signals from job portals, company career pages, news, funding announcements, Reddit, official country portals, and manual research links, then help the user decide what is worth saving, reviewing, tailoring, and applying to.

### Philosophy

Career Signal OS optimizes for decision quality, not application volume. It should make source evidence visible, label weak signals honestly, keep AI analysis cost-controlled, and avoid brittle authenticated scraping by default. The user remains the decision-maker; the app organizes signals and reduces cognitive load.

### Intended Impact

- Discover relevant companies and roles earlier.
- Reduce time wasted on noisy job boards.
- Improve application selectivity.
- Keep direct source links and evidence attached to each opportunity.
- Maintain a lightweight record of applications, next steps, and resume alignment.

## 2. Problem

The user is targeting roles that are not always easy to find with generic job-board searches:

- AI Product Manager / AIPM roles.
- Vertical AI startup roles.
- Product roles around agents, LLM workflows, AI infrastructure, and AI-enabled operations.
- Roles in selected cities, countries, and regions across India and Europe.
- Companies that are hiring indirectly because of funding, launch, expansion, or community signals.

Current job search workflows are fragmented:

- Job boards are noisy and often location-insensitive.
- LinkedIn is useful but brittle to scrape and hard to automate safely.
- News and Reddit reveal hiring signals but do not directly become application targets.
- Official country portals are useful but scattered.
- Application tracking usually happens outside the search workflow.

## 3. Goals

### Primary Goals

- Help the user find a broader and more relevant opportunity surface.
- Help the user decide whether a role is worth time.
- Let the user save and track opportunities locally.
- Keep runtime cost and operational complexity low.
- Make every recommendation inspectable and reversible.

### Secondary Goals

- Support semantic exploration across roles, industries, signals, and geographies.
- Convert news/funding/community signals into company-level leads.
- Make recurring searches repeatable through saved search templates.
- Preserve context and decisions across long-running Codex sessions.

## 4. Non-Goals

- Do not build a multi-user recruiting CRM.
- Do not automate job applications.
- Do not scrape authenticated LinkedIn pages by default.
- Do not optimize for massive crawling or enterprise scalability.
- Do not hide uncertainty behind a single opaque match score.
- Do not require paid services except optional, explicit search APIs such as SerpAPI.

## 5. Target User

One primary user:

- Ambitious candidate exploring AI/product/startup roles.
- Comfortable with broad searches and manual judgment.
- Wants better signal quality, not more random listings.
- Values low cost, local control, and quick iteration.

The product can remain opinionated around this user's workflow rather than generalizing prematurely.

## 6. Product Principles

- `Personal utility over platform completeness`: build what helps this user now.
- `Breadth first, then precision`: discover widely, then filter and save selectively.
- `Signals are not truth`: Reddit/news/funding signals must lead to verification.
- `Local-first trust`: keep profile, decisions, saved roles, and resumes local by default.
- `No brittle automation by default`: prefer official APIs, public ATS feeds, and manual launch links over risky scraping.
- `Small UI, high information density`: avoid dashboards that look impressive but slow down decisions.
- `Evidence before confidence`: show why a role is worth pursuing, not just a score.

## 7. Core Workflows

### Workflow A: Live Discovery

User enters a query such as `AI product manager`, `vertical AI`, or `agent workflows`, plus a city/country such as `Mumbai`, `Berlin`, or `Norway`.

The app returns:

- Live job results from configured APIs.
- Official country portal links.
- Expanded source links for LinkedIn, startup boards, HN/YC, and ATS-indexed searches.
- Reddit/community signals.
- News/funding/community signal links.

User can:

- Open the source.
- Copy the URL.
- Preview short context.
- Save promising roles into the queue.

### Workflow B: Scan Configured Company Sources

User clicks `Scan jobs`.

The app:

- Scans configured ATS/company boards.
- Filters for relevant keywords and locations.
- Dedupes against existing opportunities.
- Persists matched roles into the local queue.

This is the closest thing to bulk scraping in the current product, but it is scoped to configured public sources.

### Workflow C: Save and Triage Opportunity

User saves a live result, imports a URL, or pastes a JD.

The app:

- Creates an opportunity record.
- Preserves source URL, title, company, location, and description where available.
- Allows the user to review, decide, tailor, apply, or close.

### Workflow D: Evaluate Fit

For a saved opportunity, the app should help answer:

- Is this worth applying to?
- Why or why not?
- What are the biggest blockers?
- Which resume/persona angle fits best?
- What is the next step?

This workflow should be evidence-backed and cost-aware. Manual review should work even when AI analysis is not run.

### Workflow E: Track Application

User tracks the opportunity through a lightweight funnel:

- Deciding.
- Tailoring.
- Ready.
- Applied.
- Interviewing.
- Closed.

The app should store:

- Application status.
- Notes.
- Next step.
- Source URL.
- Resume used.
- Important dates where useful.

## 8. Functional Requirements

### Discovery

- Support query, location, country, and remote filters for live search.
- Return source status for each live discovery surface.
- Degrade gracefully when SerpAPI, Reddit, or any external source fails.
- Provide official portals for relevant countries.
- Infer country from common city names when possible.
- Provide manual launch links for LinkedIn and other non-scraped surfaces.
- Support saved search templates for repeatable target searches.

### Source Expansion

Must support these source categories:

- Public ATS/company boards: Ashby, Greenhouse, Lever.
- Google Jobs through SerpAPI when configured.
- Manual LinkedIn Jobs search link.
- Startup boards such as Wellfound and YC.
- HN Who is Hiring.
- Official country job portals.
- News/funding/community links.
- Reddit search and selected subreddit searches.

Should later support:

- JobSpy-backed sources where useful and stable.
- Company career-page discovery from news/funding signals.
- Lightweight RSS or API ingestion for startup/funding sources.

### Opportunity Queue

- Save live job results.
- Import public URLs.
- Paste manual JDs.
- Search saved opportunities.
- Filter by source and stage.
- Open original source links.
- Copy source links.
- View concise rows and detail drawer.

### Fit and Decision Support

- Extract or store role title, company, location, description, source, and posted date.
- Score or label rough fit when enough data exists.
- Surface blockers and missing information.
- Allow user notes and manual decisions.
- Avoid pretending confidence is high when source data is thin.

### Application Tracking

- Track queue stage and application status.
- Store next step and notes.
- Link a resume where relevant.
- Preserve history/events where practical.

### Resume Support

- Keep Resume Studio available but secondary to discovery/tracking.
- Allow a saved opportunity to link to a resume.
- Later: generate tailored bullets or resume variants only after the role is worth pursuing.

## 9. UX Requirements

### Library Page

The Library page is the home base. It should show:

- A compact opportunity queue.
- A live discovery module.
- Clear actions: `Live search`, `Scan jobs`, `Save`, `Open`, `Copy URL`.
- Compact results by default.
- Long text behind previews or detail views.

### Information Architecture

Recommended navigation:

- `Applications`: discovery, saved queue, tracking.
- `Resume Studio`: resume library and editing.
- `Profile`: candidate preferences and evaluation context.
- Optional later: `Signals`: news/company leads before they become jobs.

### UI Constraints

- Avoid landing-page-style hero sections.
- Avoid dense explanatory text in the app.
- Keep controls obvious and action-oriented.
- Keep rows scannable.
- Do not show raw long descriptions inline.
- Links must be visibly actionable and must have copy fallbacks.

## 10. Data Model Requirements

Core entities:

- `Opportunity`: saved role or job-like target.
- `Source`: URL/source metadata and validation status.
- `Application`: status, notes, next step, dates.
- `Signal`: weak external evidence such as Reddit/news/funding.
- `SavedSearch`: repeatable query/location/country/remote/source template.
- `CompanyLead`: company discovered from signals before a specific role is saved.
- `Resume`: local resume asset and metadata.

For personal use, keep the schema practical. Do not over-normalize until workflows require it.

## 11. Prioritization

### P0: Must Work

- Live search returns actionable results or clear fallback links.
- Links open or can be copied.
- Save live result to queue.
- Search/filter saved queue.
- Manual JD and URL import.
- Scan configured ATS sources.
- Official portal coverage for target geographies.
- Durable docs stay current.

### P1: Should Build Next

- Saved search templates for target searches.
- Stronger application tracking fields.
- Company-signal pipeline from news/funding/Reddit to company career pages.
- Better semantic filtering across saved opportunities.
- JobSpy proof-of-concept behind a feature flag or separate command.
- Better source quality labels, for example `direct ATS`, `aggregator`, `manual search`, `weak signal`.

### P2: Later

- Embeddings/vector search.
- Automated scheduled scans.
- CSV export.
- Reminder/automation support.
- Resume tailoring suggestions tied to saved opportunities.
- Multi-source company profile pages.

### P3: Avoid Until Needed

- Multi-user accounts.
- Hosted deployment complexity.
- Browser automation for authenticated job boards.
- Full CRM reporting.
- Fully automated applying.

## 12. Milestones

### Milestone 1: Reliable Personal Discovery Desk

Status: mostly in progress / partially implemented.

Acceptance criteria:

- User can search live sources by role/location.
- User can open/copy links.
- User can save results.
- User can scan configured ATS boards.
- User can filter saved queue.
- UI remains compact and readable.

### Milestone 2: Better Signal-to-Company Workflow

Acceptance criteria:

- User can discover companies from news/funding/Reddit signals.
- App can store company leads separately from job opportunities.
- App can open direct career pages for a company.
- User can promote a company lead into an opportunity when a role is found.

### Milestone 3: Personal Application Control Center

Acceptance criteria:

- User can see all active applications by stage.
- User can set next step, notes, and important dates.
- User can link resume versions to opportunities.
- User can close/archive noisy roles without losing history.

### Milestone 4: Semantic Fit Layer

Acceptance criteria:

- User can search semantically across saved roles.
- App can classify AIPM, vertical AI, agent, infra, platform, and industry signals.
- Fit view explains match, risks, missing data, and recommended next step.
- Analysis can run only on saved roles to control cost.

## 13. Success Metrics

Because this is for personal use, use behavioral metrics rather than vanity metrics:

- Time from search to first useful opportunity saved.
- Number of saved opportunities that are actually worth reviewing.
- Percentage of saved opportunities with a clear next step.
- Number of companies discovered from weak signals and converted to direct career-page checks.
- Reduction in irrelevant location results.
- Weekly count of high-quality applications, not total applications.

## 14. Risks and Mitigations

### Risk: Source brittleness

Mitigation:

- Prefer official APIs and public ATS endpoints.
- Provide manual launch links when scraping is brittle.
- Show source status and fallback links.

### Risk: Noise from broad discovery

Mitigation:

- Keep live search separate from saved queue.
- Require explicit `Save`.
- Add source labels and semantic filters.

### Risk: Cost creep

Mitigation:

- Run AI analysis only on saved opportunities.
- Use deterministic parsing where possible.
- Make paid APIs optional and visible.

### Risk: Overbuilding

Mitigation:

- Optimize for one user's workflow.
- Keep P0/P1 small.
- Do not add multi-user or CRM complexity.

### Risk: False signal confidence

Mitigation:

- Label Reddit/news/funding as weak signals.
- Require verification against career pages or job posts.
- Preserve source URLs.

## 15. Open Questions

- Which target searches should become default saved templates?
- Which countries should be first-class in the UI versus available in a long tail list?
- Should JobSpy run inside the API, as a CLI utility, or as a separate experimental adapter?
- What minimum application tracking fields are enough before the UI becomes CRM-like?
- Should company leads have their own page, or live inside the Library page first?

## 16. Immediate Next Build Recommendation

`Saved Searches` has now been implemented as the first persistence layer for recurring discovery.

Reason:

- It is low complexity.
- It directly supports the user's recurring searches.
- It makes live search faster to use.
- It creates a natural place to add source preferences later.
- It avoids prematurely building a crawler.

Initial saved templates:

- `AI PM / AIPM - Mumbai`
- `Vertical AI startups - India`
- `AI Product - Berlin`
- `Agent workflows - Europe remote`
- `LLM platform PM - Germany`

Company leads now provide the holding layer for weak news/funding/community signals. Next recommendation: automate company-signal enrichment so saved leads can resolve into career pages and candidate roles without manual copy/paste.
- `AI operations/product - Norway`

The next most valuable feature after that is `Company Leads`, which turns news, funding, and Reddit signals into companies to inspect directly.
