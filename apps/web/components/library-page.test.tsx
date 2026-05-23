// @vitest-environment jsdom

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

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
  it("keeps saved templates and secondary tools hidden until requested", async () => {
    renderLibraryPage();

    expect(await screen.findByRole("heading", { name: "Find better leads" })).toBeTruthy();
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
    expect(screen.getByText("Add role")).toBeTruthy();
  });
});
