// @vitest-environment jsdom

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { listResumesLocal } from "@/lib/resume-api";
import { ResumeLibraryPage } from "./resume-library-page";

vi.mock("@/lib/resume-api", () => ({
  getResumeLocal: vi.fn(),
  listResumesLocal: vi.fn(async () => []),
  saveAsResumeLocal: vi.fn()
}));

function renderResumeLibraryPage() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false }
    }
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <ResumeLibraryPage />
    </QueryClientProvider>
  );
}

afterEach(() => {
  cleanup();
  vi.mocked(listResumesLocal).mockResolvedValue([]);
});

describe("ResumeLibraryPage", () => {
  it("shows a first-use setup state when no local resumes exist", async () => {
    renderResumeLibraryPage();

    expect(await screen.findByText("No resumes found")).toBeTruthy();
    expect(screen.getByText(/RESUME_DATA_ROOT/)).toBeTruthy();
  });

  it("shows setup guidance when the local resume route fails", async () => {
    vi.mocked(listResumesLocal).mockRejectedValueOnce(new Error("Request failed (500): missing path"));

    renderResumeLibraryPage();

    expect(await screen.findByText("Resume library is not reachable")).toBeTruthy();
    expect(screen.getByText(/Resume Studio runs without FastAPI/)).toBeTruthy();
  });
});
