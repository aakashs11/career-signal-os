// @vitest-environment jsdom

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { getOpportunity, listResumes } from "@/lib/api";
import { OpportunityDrawer } from "./opportunity-drawer";

vi.mock("@/lib/api", () => ({
  attachResume: vi.fn(),
  getOpportunity: vi.fn(),
  listResumes: vi.fn(async () => []),
  patchOpportunity: vi.fn()
}));

function renderOpportunityDrawer() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false }
    }
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <OpportunityDrawer opportunityId="opp-1" open onClose={() => undefined} />
    </QueryClientProvider>
  );
}

afterEach(() => {
  cleanup();
  vi.mocked(listResumes).mockResolvedValue([]);
});

describe("OpportunityDrawer", () => {
  it("shows a decision receipt above secondary details", async () => {
    vi.mocked(getOpportunity).mockResolvedValue({
      opportunity: {
        id: "opp-1",
        title: "AI Product Manager",
        company_name: "Acme AI",
        location: "Berlin",
        source_display_url: "https://example.com/job",
        source_vendor: "manual",
        source_validation_status: "validated",
        source_kind: "manual_link",
        workflow_status: "reviewing",
        fit_verdict: "worth_exploring",
        confidence: 0.82,
        disagreement_level: "medium",
        recommended_action: "apply_with_reframing",
        why_fit_summary: "Strong product and AI platform overlap.",
        why_not_summary: "Compensation and timezone need verification.",
        created_at: "2026-05-23T00:00:00Z",
        updated_at: "2026-05-23T00:00:00Z",
        queue_stage: "review",
        analysis_status: "completed"
      },
      sources: [],
      application_record: {
        id: "app-1",
        status: "deciding",
        notes: "",
        next_step: "Ask about team ownership",
        applied_at: null,
        last_contact_at: null,
        contact_log: []
      },
      linked_resume: null,
      link_analysis: {
        id: "analysis-1",
        source_url: "https://example.com/job",
        status: "completed",
        current_stage: "finalize",
        progress_percent: 100,
        verdict: "worth_exploring",
        confidence: 0.82,
        disagreement_level: "medium",
        recommended_next_action: "apply_with_reframing",
        why_fit_summary: "Strong product and AI platform overlap.",
        why_not_summary: "Compensation and timezone need verification.",
        top_strengths: ["AI product strategy"],
        blocking_risks: ["Timezone unclear"],
        key_questions: ["Who owns model quality?"],
        recommended_steps: ["Tailor resume to eval work"],
        created_at: "2026-05-23T00:00:00Z",
        updated_at: "2026-05-23T00:00:00Z",
        source_evidence: [
          {
            id: "ev-1",
            kind: "jd",
            label: "AI ownership",
            snippet: "Own AI platform roadmap and evaluation workflows.",
            confidence: 0.91
          }
        ],
        adjacent_personas: [],
        council: {
          id: "council-1",
          protocol: "debate",
          models_used: [],
          confidence: 0.74,
          disagreement_level: "medium",
          consensus_summary: "Worth exploring if ownership is real.",
          dissent_summary: "One reviewer flagged vague scope.",
          ballots: []
        }
      },
      batch_role: null
    });

    renderOpportunityDrawer();

    expect(await screen.findByText("Decision receipt")).toBeTruthy();
    expect(screen.getByText("Recommended action")).toBeTruthy();
    expect(screen.getByText("Confidence")).toBeTruthy();
    expect(screen.getByText("Top evidence")).toBeTruthy();
    expect(screen.getByText("Model dissent")).toBeTruthy();
    expect(screen.getByText(/One reviewer flagged vague scope/)).toBeTruthy();
  });
});
