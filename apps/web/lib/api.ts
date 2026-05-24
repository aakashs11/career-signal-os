import {
  CandidateProfile,
  Company,
  CompanyLead,
  CompanyLeadPromoteResult,
  CompanyLeadSourceType,
  LibrarySummary,
  OpportunityDetail,
  OpportunityEvent,
  OpportunityImportResult,
  OpportunityListItem,
  OpportunityLiveSaveResult,
  OpportunityLiveSearchResult,
  OpportunityScanResult,
  ResumeDocument,
  ResumeDocumentIndex,
  ResumeGenerateResult,
  Role,
  Run,
  SavedSearch,
  SavedSearchRunResult
} from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export function buildApiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(buildApiUrl(path), {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });

  if (!response.ok) {
    const detail = await response.text();
    try {
      const parsed = JSON.parse(detail) as { detail?: string };
      throw new Error(parsed.detail || `Request failed (${response.status}).`);
    } catch {
      throw new Error(`Request failed (${response.status}): ${detail}`);
    }
  }

  return (await response.json()) as T;
}

export async function getProfile(): Promise<CandidateProfile> {
  return request<CandidateProfile>("/api/profile");
}

export async function updateProfile(payload: CandidateProfile): Promise<CandidateProfile> {
  return request<CandidateProfile>("/api/profile", {
    method: "PUT",
    body: JSON.stringify(payload)
  });
}

export async function getLibrarySummary(): Promise<LibrarySummary> {
  return request<LibrarySummary>("/api/library/summary");
}

export async function listOpportunities(params: {
  q?: string;
  workflow_status?: string;
  source_kind?: string;
  fit_verdict?: string;
  recommended_action?: string;
  page?: number;
  page_size?: number;
  sort?: string;
}): Promise<{ items: OpportunityListItem[]; total: number }> {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value != null && value !== "") {
      search.set(key, String(value));
    }
  }
  return request<{ items: OpportunityListItem[]; total: number }>(
    `/api/opportunities${search.size ? `?${search.toString()}` : ""}`
  );
}

export async function importOpportunityLink(
  url: string,
  targetPersonaOverride?: string
): Promise<OpportunityImportResult> {
  return request<OpportunityImportResult>("/api/opportunities/import-link", {
    method: "POST",
    body: JSON.stringify({ url, target_persona_override: targetPersonaOverride || null })
  });
}

export async function importManualOpportunity(payload: {
  title: string;
  company_name: string;
  job_description: string;
  location?: string;
  work_mode?: string;
  compensation_text?: string;
  source_url?: string;
  target_persona_override?: string;
}): Promise<OpportunityImportResult> {
  return request<OpportunityImportResult>("/api/opportunities/import-manual", {
    method: "POST",
    body: JSON.stringify({
      ...payload,
      location: payload.location || null,
      work_mode: payload.work_mode || null,
      compensation_text: payload.compensation_text || null,
      source_url: payload.source_url || null,
      target_persona_override: payload.target_persona_override || null
    })
  });
}

export async function scanOpportunities(): Promise<OpportunityScanResult> {
  return request<OpportunityScanResult>("/api/opportunities/scan", {
    method: "POST",
    body: JSON.stringify({})
  });
}

export async function liveSearchOpportunities(payload: {
  query: string;
  location?: string;
  country?: string;
  remote?: boolean;
  max_results?: number;
}): Promise<OpportunityLiveSearchResult> {
  return request<OpportunityLiveSearchResult>("/api/opportunities/live-search", {
    method: "POST",
    body: JSON.stringify({
      query: payload.query,
      location: payload.location || null,
      country: payload.country || null,
      remote: Boolean(payload.remote),
      max_results: payload.max_results ?? 20
    })
  });
}

export async function saveLiveSearchResult(payload: {
  title: string;
  company: string;
  location?: string;
  source?: string;
  url: string;
  posted_at?: string;
  description?: string;
}): Promise<OpportunityLiveSaveResult> {
  return request<OpportunityLiveSaveResult>("/api/opportunities/live-search/save", {
    method: "POST",
    body: JSON.stringify({
      ...payload,
      location: payload.location || null,
      source: payload.source || null,
      posted_at: payload.posted_at || null,
      description: payload.description || null
    })
  });
}

export async function listSavedSearches(): Promise<SavedSearch[]> {
  const data = await request<{ items: SavedSearch[] }>("/api/saved-searches");
  return data.items;
}

export async function createSavedSearch(payload: {
  label: string;
  query: string;
  location?: string;
  country?: string;
  remote?: boolean;
  max_results?: number;
}): Promise<SavedSearch> {
  return request<SavedSearch>("/api/saved-searches", {
    method: "POST",
    body: JSON.stringify({
      label: payload.label,
      query: payload.query,
      location: payload.location || null,
      country: payload.country || null,
      remote: Boolean(payload.remote),
      max_results: payload.max_results ?? 20
    })
  });
}

export async function runSavedSearch(savedSearchId: string): Promise<SavedSearchRunResult> {
  return request<SavedSearchRunResult>(`/api/saved-searches/${savedSearchId}/run`, {
    method: "POST"
  });
}

export async function listCompanyLeads(): Promise<CompanyLead[]> {
  const data = await request<{ items: CompanyLead[] }>("/api/company-leads");
  return data.items;
}

export async function createCompanyLead(payload: {
  company_name: string;
  signal_title: string;
  signal_summary?: string;
  source_url: string;
  source_type: CompanyLeadSourceType;
  confidence?: number;
  career_page_url?: string;
  notes?: string;
}): Promise<CompanyLead> {
  return request<CompanyLead>("/api/company-leads", {
    method: "POST",
    body: JSON.stringify({
      company_name: payload.company_name,
      signal_title: payload.signal_title,
      signal_summary: payload.signal_summary || null,
      source_url: payload.source_url,
      source_type: payload.source_type,
      confidence: payload.confidence ?? 0.35,
      career_page_url: payload.career_page_url || null,
      notes: payload.notes || null
    })
  });
}

export async function promoteCompanyLead(
  leadId: string,
  payload: {
    title: string;
    job_url: string;
    location?: string;
    description?: string;
  }
): Promise<CompanyLeadPromoteResult> {
  return request<CompanyLeadPromoteResult>(`/api/company-leads/${leadId}/promote`, {
    method: "POST",
    body: JSON.stringify({
      title: payload.title,
      job_url: payload.job_url,
      location: payload.location || null,
      description: payload.description || null
    })
  });
}

export async function getOpportunity(opportunityId: string): Promise<OpportunityDetail> {
  return request<OpportunityDetail>(`/api/opportunities/${opportunityId}`);
}

export async function patchOpportunity(
  opportunityId: string,
  payload: Record<string, unknown>
): Promise<OpportunityDetail> {
  return request<OpportunityDetail>(`/api/opportunities/${opportunityId}`, {
    method: "PATCH",
    body: JSON.stringify(payload)
  });
}

export async function attachResume(
  opportunityId: string,
  resumeId: string
): Promise<OpportunityDetail> {
  return request<OpportunityDetail>(`/api/opportunities/${opportunityId}/attach-resume`, {
    method: "POST",
    body: JSON.stringify({ resume_id: resumeId })
  });
}

export function opportunityEventsUrl(opportunityId: string): string {
  return buildApiUrl(`/api/opportunities/${opportunityId}/events`);
}

export async function listResumes(): Promise<ResumeDocumentIndex[]> {
  return request<ResumeDocumentIndex[]>("/api/resumes");
}

export async function getResume(resumeId: string): Promise<ResumeDocument> {
  return request<ResumeDocument>(`/api/resumes/${resumeId}`);
}

export async function updateResume(
  resumeId: string,
  payload: Record<string, unknown>
): Promise<ResumeDocument> {
  return request<ResumeDocument>(`/api/resumes/${resumeId}`, {
    method: "PUT",
    body: JSON.stringify(payload)
  });
}

export async function duplicateResume(payload: {
  source_resume_id: string;
  display_name: string;
  linked_opportunity_id?: string | null;
}): Promise<ResumeDocument> {
  return request<ResumeDocument>("/api/resumes/duplicate", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function generateResume(resumeId: string): Promise<ResumeGenerateResult> {
  return request<ResumeGenerateResult>(`/api/resumes/${resumeId}/generate`, {
    method: "POST"
  });
}

export function resumePdfUrl(resumeId: string): string {
  return buildApiUrl(`/api/resumes/${resumeId}/pdf`);
}

export async function listRuns(): Promise<Run[]> {
  const data = await request<{ items: Run[] }>("/api/runs");
  return data.items;
}

export async function createRun(label: string): Promise<Run> {
  return request<Run>("/api/runs", {
    method: "POST",
    body: JSON.stringify({ label })
  });
}

export async function executeRun(runId: string): Promise<Run> {
  return request<Run>(`/api/runs/${runId}/execute`, {
    method: "POST"
  });
}

export async function listRunCompanies(runId: string): Promise<Company[]> {
  const data = await request<{ items: Company[] }>(`/api/runs/${runId}/companies`);
  return data.items;
}

export async function listRunRoles(runId: string): Promise<Role[]> {
  const data = await request<{ items: Role[] }>(`/api/runs/${runId}/roles`);
  return data.items;
}

export async function fetchRunReport(runId: string): Promise<string> {
  const data = await request<{ markdown_body: string }>(`/api/runs/${runId}/report`);
  return data.markdown_body;
}

export type { OpportunityEvent };
