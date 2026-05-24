// @vitest-environment jsdom

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  createCompanyLead,
  createSavedSearch,
  listCompanyLeads,
  listOpportunities,
  listSavedSearches,
  liveSearchOpportunities,
  promoteCompanyLead,
  runSavedSearch
} from "@/lib/api";
import { LibraryPage } from "./library-page";

vi.mock("@/lib/api", () => ({
  createCompanyLead: vi.fn(),
  importManualOpportunity: vi.fn(),
  importOpportunityLink: vi.fn(),
  createSavedSearch: vi.fn(),
  listCompanyLeads: vi.fn(async () => []),
  listOpportunities: vi.fn(async () => ({ items: [], total: 0 })),
  listSavedSearches: vi.fn(async () => []),
  liveSearchOpportunities: vi.fn(),
  promoteCompanyLead: vi.fn(),
  runSavedSearch: vi.fn(),
  saveLiveSearchResult: vi.fn(),
  scanOpportunities: vi.fn()
}));

vi.mock("@/components/opportunity-drawer", () => ({
  OpportunityDrawer: () => null
}));

function renderLibraryPage() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false }
    }
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <LibraryPage />
    </QueryClientProvider>
  );
}

afterEach(() => cleanup());

describe("LibraryPage", () => {
  afterEach(() => {
    vi.mocked(listOpportunities).mockResolvedValue({ items: [], total: 0 });
    vi.mocked(listCompanyLeads).mockResolvedValue([]);
    vi.mocked(listSavedSearches).mockResolvedValue([]);
    vi.mocked(createCompanyLead).mockReset();
    vi.mocked(liveSearchOpportunities).mockReset();
    vi.mocked(promoteCompanyLead).mockReset();
    vi.mocked(createSavedSearch).mockReset();
    vi.mocked(runSavedSearch).mockReset();
  });

  it("keeps saved templates and secondary tools hidden until requested", async () => {
    renderLibraryPage();

    expect(await screen.findByRole("heading", { name: "Review a role before you apply" })).toBeTruthy();
    expect(screen.getByRole("button", { name: /Live search/i })).toBeTruthy();

    expect(screen.queryByRole("button", { name: "AIPM Mumbai" })).toBeNull();
    expect(screen.queryByText("Workflow shortcuts")).toBeNull();
    expect(screen.queryByLabelText("Search applications")).toBeNull();
    expect(screen.queryByText("Country portals")).toBeNull();
    expect(screen.queryByText("Add role")).toBeNull();

    fireEvent.click(screen.getByText("Templates"));
    expect(screen.getByRole("button", { name: "AIPM Mumbai" })).toBeTruthy();

    fireEvent.click(screen.getByText("More tools"));
    expect(screen.getByText("Workflow shortcuts")).toBeTruthy();
    expect(screen.getByLabelText("Search applications")).toBeTruthy();
    expect(screen.getByText("Country portals")).toBeTruthy();
  });

  it("keeps pasted job description import visible as the primary workflow", async () => {
    renderLibraryPage();

    expect(await screen.findByRole("heading", { name: "Paste a job description" })).toBeTruthy();
    expect(screen.getByPlaceholderText("Paste the job description")).toBeTruthy();
    expect(screen.getByRole("button", { name: /Analyze description/i })).toBeTruthy();
  });

  it("shows setup guidance when the opportunities API cannot be reached", async () => {
    vi.mocked(listOpportunities).mockRejectedValueOnce(new Error("Failed to fetch"));

    renderLibraryPage();

    expect(await screen.findByText("Opportunity API is not reachable")).toBeTruthy();
    expect(screen.getByText(/NEXT_PUBLIC_API_BASE_URL/)).toBeTruthy();
  });

  it("opens live job and signal links in a new tab", async () => {
    vi.mocked(liveSearchOpportunities).mockResolvedValueOnce({
      searched_at: "2026-05-23T00:00:00Z",
      job_results: [
        {
          title: "AI Product Manager",
          company: "Acme AI",
          location: "Berlin",
          source: "Google Jobs",
          url: "https://example.com/job",
          posted_at: "today",
          description: "Own AI product workflows."
        }
      ],
      source_status: [{ source: "serpapi", status: "ok", message: "1 result" }],
      official_portals: [
        {
          country: "Germany",
          source: "Make it in Germany",
          url: "https://example.com/portal",
          coverage: "Official portal",
          search_url: "https://example.com/portal-search",
          suggested_query: "AI product manager Berlin"
        }
      ],
      reddit_signals: [
        {
          title: "Hiring signal",
          subreddit: "berlinstartups",
          url: "https://example.com/reddit",
          score: 4,
          comments: 2,
          created_utc: 1779494400,
          snippet: "Team is hiring."
        }
      ],
      news_signals: [{ source: "News", url: "https://example.com/news", coverage: "Funding" }],
      source_links: [{ source: "LinkedIn Jobs", url: "https://example.com/linkedin", coverage: "Manual search" }]
    });

    renderLibraryPage();
    fireEvent.click(await screen.findByRole("button", { name: /Live search/i }));

    expect(await screen.findByText("AI Product Manager")).toBeTruthy();
    const externalLinks = screen
      .getAllByRole("link")
      .filter((link) => link.getAttribute("href")?.startsWith("https://example.com"));

    expect(externalLinks.length).toBeGreaterThan(0);
    for (const link of externalLinks) {
      expect(link.getAttribute("target")).toBe("_blank");
      expect(link.getAttribute("rel")).toContain("noopener");
      expect(link.getAttribute("rel")).toContain("noreferrer");
    }
  });

  it("loads saved searches, reruns one, and records current search drafts", async () => {
    vi.mocked(listSavedSearches).mockResolvedValue([
      {
        id: "saved-1",
        label: "Stored Europe",
        query: "agent workflows product",
        location: "Europe",
        country: "",
        remote: true,
        max_results: 10,
        source_preference: null,
        active: true,
        last_run_at: "2026-05-23T09:00:00Z",
        last_result_count: 3,
        last_run_status: "ok",
        run_count: 2,
        created_at: "2026-05-22T09:00:00Z",
        updated_at: "2026-05-23T09:00:00Z"
      }
    ]);
    vi.mocked(runSavedSearch).mockResolvedValueOnce({
      saved_search: {
        id: "saved-1",
        label: "Stored Europe",
        query: "agent workflows product",
        location: "Europe",
        country: "",
        remote: true,
        max_results: 10,
        source_preference: null,
        active: true,
        last_run_at: "2026-05-23T10:00:00Z",
        last_result_count: 1,
        last_run_status: "ok",
        run_count: 3,
        created_at: "2026-05-22T09:00:00Z",
        updated_at: "2026-05-23T10:00:00Z"
      },
      result: {
        searched_at: "2026-05-23T10:00:00Z",
        job_results: [
          {
            title: "AI Product Lead",
            company: "Example AI",
            location: "Remote Europe",
            source: "Google Jobs",
            url: "https://example.com/saved",
            posted_at: "today",
            description: "Own agent workflow products."
          }
        ],
        source_status: [{ source: "serpapi", status: "ok", message: "1 result" }],
        official_portals: [],
        reddit_signals: [],
        news_signals: [],
        source_links: []
      }
    });
    vi.mocked(createSavedSearch).mockResolvedValueOnce({
      id: "saved-2",
      label: "AI product manager - Mumbai",
      query: "AI product manager",
      location: "Mumbai",
      country: "",
      remote: false,
      max_results: 20,
      source_preference: null,
      active: true,
      last_run_at: null,
      last_result_count: 0,
      last_run_status: null,
      run_count: 0,
      created_at: "2026-05-23T11:00:00Z",
      updated_at: "2026-05-23T11:00:00Z"
    });

    renderLibraryPage();
    fireEvent.click(await screen.findByText("Templates"));

    expect(await screen.findByText("Stored Europe")).toBeTruthy();
    expect(screen.getByText("3 last")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Save current search" }));
    await waitFor(() => expect(createSavedSearch).toHaveBeenCalled());
    expect(vi.mocked(createSavedSearch).mock.calls[0]?.[0]).toEqual({
      label: "AI product manager - Mumbai",
      query: "AI product manager",
      location: "Mumbai",
      country: "",
      remote: false,
      max_results: 20
    });

    fireEvent.click(screen.getByRole("button", { name: "Run Stored Europe" }));
    expect(await screen.findByText("AI Product Lead")).toBeTruthy();
    expect(vi.mocked(runSavedSearch).mock.calls[0]?.[0]).toBe("saved-1");
  });

  it("saves weak signals as company leads and promotes researched leads", async () => {
    vi.mocked(listCompanyLeads).mockResolvedValue([
      {
        id: "lead-1",
        company_name: "Example AI",
        signal_title: "Example AI raises funding",
        signal_summary: "Funding signal",
        source_url: "https://example.com/news",
        source_type: "news",
        confidence: 0.65,
        status: "researching",
        career_page_url: "https://example.com/careers",
        notes: null,
        last_checked_at: null,
        opportunity_id: null,
        created_at: "2026-05-24T00:00:00Z",
        updated_at: "2026-05-24T00:00:00Z"
      }
    ]);
    vi.mocked(liveSearchOpportunities).mockResolvedValueOnce({
      searched_at: "2026-05-24T00:00:00Z",
      job_results: [],
      source_status: [{ source: "serpapi", status: "ok", message: "ok" }],
      official_portals: [],
      reddit_signals: [
        {
          title: "Example AI is hiring PMs",
          subreddit: "ProductManagement",
          url: "https://example.com/reddit",
          score: 8,
          comments: 3,
          created_utc: 1779494400,
          snippet: "Team is hiring around agents."
        }
      ],
      news_signals: [{ source: "Google News", url: "https://example.com/news-2", coverage: "Funding and hiring" }],
      source_links: []
    });
    vi.mocked(createCompanyLead).mockResolvedValueOnce({
      id: "lead-2",
      company_name: "Example AI is hiring PMs",
      signal_title: "Example AI is hiring PMs",
      signal_summary: "Team is hiring around agents.",
      source_url: "https://example.com/reddit",
      source_type: "reddit",
      confidence: 0.4,
      status: "new",
      career_page_url: null,
      notes: null,
      last_checked_at: null,
      opportunity_id: null,
      created_at: "2026-05-24T00:00:00Z",
      updated_at: "2026-05-24T00:00:00Z"
    });
    vi.mocked(promoteCompanyLead).mockResolvedValueOnce({
      lead: {
        id: "lead-1",
        company_name: "Example AI",
        signal_title: "Example AI raises funding",
        signal_summary: "Funding signal",
        source_url: "https://example.com/news",
        source_type: "news",
        confidence: 0.65,
        status: "promoted",
        career_page_url: "https://example.com/careers",
        notes: null,
        last_checked_at: "2026-05-24T01:00:00Z",
        opportunity_id: "opportunity-1",
        created_at: "2026-05-24T00:00:00Z",
        updated_at: "2026-05-24T01:00:00Z"
      },
      opportunity_id: "opportunity-1",
      created: true
    });

    renderLibraryPage();
    fireEvent.click(await screen.findByRole("button", { name: /Live search/i }));
    fireEvent.click(await screen.findByRole("button", { name: "Save lead from Example AI is hiring PMs" }));

    await waitFor(() => expect(createCompanyLead).toHaveBeenCalled());
    expect(vi.mocked(createCompanyLead).mock.calls[0]?.[0]).toMatchObject({
      company_name: "Example AI is hiring PMs",
      source_type: "reddit",
      source_url: "https://example.com/reddit"
    });

    fireEvent.click(screen.getByText("More tools"));
    expect(await screen.findByText("Example AI raises funding")).toBeTruthy();
    fireEvent.change(screen.getByLabelText("Role title for Example AI"), {
      target: { value: "AI Product Manager" }
    });
    fireEvent.change(screen.getByLabelText("Role URL for Example AI"), {
      target: { value: "https://example.com/jobs/ai-pm" }
    });
    fireEvent.click(screen.getByRole("button", { name: "Promote Example AI" }));

    await waitFor(() => expect(promoteCompanyLead).toHaveBeenCalled());
    expect(vi.mocked(promoteCompanyLead).mock.calls[0]?.[0]).toBe("lead-1");
    expect(vi.mocked(promoteCompanyLead).mock.calls[0]?.[1]).toMatchObject({
      title: "AI Product Manager",
      job_url: "https://example.com/jobs/ai-pm"
    });
  });
});
