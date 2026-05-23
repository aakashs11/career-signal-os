// @vitest-environment jsdom

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { listOpportunities, liveSearchOpportunities } from "@/lib/api";
import { LibraryPage } from "./library-page";

vi.mock("@/lib/api", () => ({
  importManualOpportunity: vi.fn(),
  importOpportunityLink: vi.fn(),
  listOpportunities: vi.fn(async () => ({ items: [], total: 0 })),
  liveSearchOpportunities: vi.fn(),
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
    vi.mocked(liveSearchOpportunities).mockReset();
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
});
