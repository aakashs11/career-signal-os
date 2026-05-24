export type RunStatus = "pending" | "running" | "completed" | "failed";
export type LinkAnalysisStatus = RunStatus;
export type FetchStrategy = "ats_parser" | "static_fetch" | "browser_fallback";
export type LinkVerdict =
  | "strong_fit"
  | "worth_exploring"
  | "weak_fit"
  | "skip"
  | "blocked"
  | "needs_review";
export type RecommendedAction =
  | "apply_now"
  | "apply_with_reframing"
  | "monitor"
  | "skip"
  | "needs_review";
export type DisagreementLevel = "low" | "medium" | "high";
export type OpportunitySourceKind = "manual_link" | "market_scan" | "imported_history";
export type SourceValidationStatus = "pending" | "validated" | "broken" | "synthetic";
export type OpportunityWorkflowStatus =
  | "new"
  | "reviewing"
  | "resume_in_progress"
  | "ready_to_apply"
  | "applied"
  | "archived";
export type OpportunityAnalysisKind = "link" | "batch";
export type QueueStage = "review" | "tailor" | "ready" | "applied" | "interviewing" | "closed";
export type OpportunityOriginType = "link_analysis" | "batch_role" | "manual" | "market_scan";
export type ApplicationStatus =
  | "not_started"
  | "deciding"
  | "tailoring_resume"
  | "ready_to_apply"
  | "applied"
  | "interviewing"
  | "rejected"
  | "archived";

export interface CandidateProfile {
  id?: string | null;
  name: string;
  headline: string;
  current_role: string;
  strengths: string[];
  priorities: string[];
  dealbreakers: string[];
  preferred_locations: string[];
  default_resume_id?: string | null;
}

export interface Run {
  id: string;
  label: string;
  status: RunStatus;
  current_stage: string;
  progress_percent: number;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface Company {
  id: string;
  run_id: string;
  name: string;
  hq_location?: string | null;
  india_office_location?: string | null;
  stage: string;
  one_liner?: string | null;
  relevance_reason?: string | null;
  source_url: string;
  filtered_out: boolean;
  filter_reason?: string | null;
}

export type CompanyLeadSourceType = "news" | "reddit" | "community" | "official_portal" | "manual";
export type CompanyLeadStatus = "new" | "researching" | "role_found" | "promoted" | "archived";

export interface CompanyLead {
  id: string;
  company_name: string;
  signal_title: string;
  signal_summary?: string | null;
  source_url: string;
  source_type: CompanyLeadSourceType;
  confidence: number;
  status: CompanyLeadStatus;
  career_page_url?: string | null;
  notes?: string | null;
  last_checked_at?: string | null;
  opportunity_id?: string | null;
  created_at: string;
  updated_at: string;
}

export interface CompanyLeadPromoteResult {
  lead: CompanyLead;
  opportunity_id: string;
  created: boolean;
}

export interface RoleSignal {
  compensation_min_lpa?: number | null;
  compensation_max_lpa?: number | null;
  compensation_source?: string | null;
  wlb_signal: string;
  wlb_notes?: string | null;
  ai_team_size_estimate?: number | null;
  ai_team_context?: string | null;
  recent_news?: string | null;
  confidence: number;
}

export interface RoleScore {
  weighted_score: number;
  dimension_scores: Record<string, number>;
  dimension_reasoning: Record<string, string>;
  dealbreakers_triggered: string[];
  confidence: number;
}

export interface Role {
  id: string;
  run_id: string;
  company_id: string;
  title: string;
  location_city?: string | null;
  work_mode: string;
  seniority_level?: string | null;
  jd_summary?: string | null;
  responsibilities: string[];
  required_skills: string[];
  nice_to_have_skills: string[];
  source_url: string;
  source_type: string;
  posted_at?: string | null;
  age_days?: number | null;
  verdict: string;
  signal?: RoleSignal | null;
  score?: RoleScore | null;
}

export interface EvidenceItem {
  id: string;
  kind: string;
  label: string;
  snippet: string;
  source_locator?: string | null;
  confidence: number;
}

export interface PersonaRecommendation {
  id: string;
  name: string;
  why_this_persona: string;
  fit_delta_vs_primary: number;
  required_signals: string[];
  missing_signals: string[];
  resume_reframing: string;
  interview_angle: string;
  confidence: number;
}

export interface CouncilBallotSummary {
  id: string;
  model_label: string;
  provider: string;
  model: string;
  stance?: string | null;
  fit_score?: number | null;
  confidence?: number | null;
  reasoning_summary?: string | null;
  payload: Record<string, unknown>;
}

export interface CouncilSummary {
  id: string;
  protocol: string;
  models_used: Array<{ provider: string; model: string; label: string }>;
  chairman_model?: string | null;
  confidence: number;
  disagreement_level: DisagreementLevel;
  consensus_summary?: string | null;
  dissent_summary?: string | null;
  latency_ms?: number | null;
  ballots: CouncilBallotSummary[];
}

export interface NormalizedJobPosting {
  id: string;
  vendor?: string | null;
  title: string;
  company: string;
  location?: string | null;
  work_mode?: string | null;
  employment_type?: string | null;
  seniority?: string | null;
  compensation_text?: string | null;
  posted_at_raw?: string | null;
  jd_summary?: string | null;
  responsibilities: string[];
  required_skills: string[];
  preferred_skills: string[];
  raw_text: string;
  extraction_confidence: number;
}

export interface LinkAnalysis {
  id: string;
  source_url: string;
  normalized_url?: string | null;
  status: LinkAnalysisStatus;
  current_stage: string;
  progress_percent: number;
  stage_notes?: string | null;
  vendor?: string | null;
  fetch_strategy?: FetchStrategy | null;
  target_persona_override?: string | null;
  verdict?: LinkVerdict | null;
  score_band?: string | null;
  confidence?: number | null;
  disagreement_level?: DisagreementLevel | null;
  recommended_next_action?: RecommendedAction | null;
  why_fit_summary?: string | null;
  why_not_summary?: string | null;
  top_strengths: string[];
  blocking_risks: string[];
  key_questions: string[];
  recommended_steps: string[];
  created_at: string;
  updated_at: string;
  posting?: NormalizedJobPosting | null;
  source_evidence: EvidenceItem[];
  council?: CouncilSummary | null;
  adjacent_personas: PersonaRecommendation[];
}

export interface Opportunity {
  id: string;
  title: string;
  company_name: string;
  location?: string | null;
  work_mode?: string | null;
  normalized_url?: string | null;
  source_display_url: string;
  resolved_source_url?: string | null;
  source_vendor?: string | null;
  source_validation_status: SourceValidationStatus;
  source_http_status?: number | null;
  source_checked_at?: string | null;
  source_error?: string | null;
  source_kind: OpportunitySourceKind;
  workflow_status: OpportunityWorkflowStatus;
  fit_verdict?: string | null;
  score_band?: string | null;
  confidence?: number | null;
  disagreement_level?: DisagreementLevel | null;
  recommended_action?: RecommendedAction | null;
  why_fit_summary?: string | null;
  why_not_summary?: string | null;
  primary_resume_id?: string | null;
  latest_analysis_kind?: OpportunityAnalysisKind | null;
  latest_analysis_ref_id?: string | null;
  created_at: string;
  updated_at: string;
  application_status?: ApplicationStatus | null;
  next_step?: string | null;
  applied_at?: string | null;
  linked_resume_name?: string | null;
  queue_stage?: QueueStage;
  analysis_status?: RunStatus | null;
  scan_score?: number | null;
  role_family?: string | null;
  role_family_label?: string | null;
  industry_tags?: string[];
}

export type OpportunityListItem = Opportunity;

export interface OpportunitySource {
  id: string;
  origin_type: OpportunityOriginType;
  source_url: string;
  source_label?: string | null;
  vendor?: string | null;
  run_id?: string | null;
  role_id?: string | null;
  link_analysis_id?: string | null;
  captured_at: string;
  raw_metadata: Record<string, unknown>;
}

export interface ApplicationRecord {
  id: string;
  status: ApplicationStatus;
  notes?: string | null;
  next_step?: string | null;
  applied_at?: string | null;
  last_contact_at?: string | null;
  contact_log: Array<Record<string, unknown>>;
}

export interface LinkedResume {
  id: string;
  display_name: string;
  canonical_path: string;
  latest_pdf_path?: string | null;
  template_style: string;
}

export interface BatchRoleAnalysis {
  role_id: string;
  run_id: string;
  run_label: string;
  company_name: string;
  title: string;
  source_url: string;
  source_type: string;
  location_city?: string | null;
  work_mode: string;
  seniority_level?: string | null;
  jd_summary?: string | null;
  responsibilities: string[];
  required_skills: string[];
  nice_to_have_skills: string[];
  verdict: string;
  weighted_score?: number | null;
  dimension_scores: Record<string, number>;
  dimension_reasoning: Record<string, string>;
  dealbreakers_triggered: string[];
  score_confidence?: number | null;
  compensation_min_lpa?: number | null;
  compensation_max_lpa?: number | null;
  compensation_source?: string | null;
  wlb_signal?: string | null;
  wlb_notes?: string | null;
  ai_team_size_estimate?: number | null;
  ai_team_context?: string | null;
  recent_news?: string | null;
  updated_at: string;
}

export interface OpportunityDetail {
  opportunity: Opportunity;
  sources: OpportunitySource[];
  application_record: ApplicationRecord;
  linked_resume?: LinkedResume | null;
  link_analysis?: LinkAnalysis | null;
  batch_role?: BatchRoleAnalysis | null;
}

export interface LibrarySummary {
  total_opportunities: number;
  needs_review: number;
  ready_to_apply: number;
  resume_in_progress: number;
  applied: number;
}

export interface OpportunityImportResult {
  opportunity_id: string;
  analysis_id: string;
  status: string;
}

export interface OpportunityScanResult {
  scanned_sources: number;
  fetched_jobs: number;
  matched_jobs: number;
  created: number;
  updated: number;
  skipped: number;
  errors: string[];
}

export interface LiveJobResult {
  title: string;
  company: string;
  location: string;
  source: string;
  url: string;
  posted_at: string;
  description: string;
}

export interface LiveSourceStatus {
  source: string;
  status: string;
  message: string;
}

export interface OfficialPortalResult {
  country: string;
  source: string;
  url: string;
  coverage: string;
  search_url: string;
  suggested_query: string;
}

export interface RedditSignalResult {
  title: string;
  subreddit: string;
  url: string;
  score: number;
  comments: number;
  created_utc: number;
  snippet: string;
}

export interface NewsSignalLink {
  source: string;
  url: string;
  coverage: string;
}

export interface SourceDiscoveryLink {
  source: string;
  url: string;
  coverage: string;
}

export interface OpportunityLiveSearchResult {
  searched_at: string;
  job_results: LiveJobResult[];
  source_status: LiveSourceStatus[];
  official_portals: OfficialPortalResult[];
  reddit_signals: RedditSignalResult[];
  news_signals: NewsSignalLink[];
  source_links: SourceDiscoveryLink[];
}

export interface SavedSearch {
  id: string;
  label: string;
  query: string;
  location?: string | null;
  country?: string | null;
  remote: boolean;
  max_results: number;
  source_preference?: string | null;
  active: boolean;
  last_run_at?: string | null;
  last_result_count: number;
  last_run_status?: string | null;
  run_count: number;
  created_at: string;
  updated_at: string;
}

export interface SavedSearchRunResult {
  saved_search: SavedSearch;
  result: OpportunityLiveSearchResult;
}

export interface OpportunityLiveSaveResult {
  opportunity_id: string;
  created: boolean;
  status: string;
}

export interface OpportunityEvent {
  opportunity_id: string;
  status: string;
  current_stage: string;
  progress_percent: number;
  stage_notes?: string | null;
  analysis_id?: string | null;
}

export interface ResumePersonal {
  name: string;
  titles: string[];
  phone: string;
  email: string;
  location: string;
  linkedin: string;
  github?: string;
  website?: string;
}

export interface ResumeBullet {
  heading?: string;
  text: string;
  tags?: string[];
}

export interface ResumeExperienceEntry {
  title: string;
  company: string;
  location: string;
  start_date: string;
  end_date: string;
  description: string;
  bullets: ResumeBullet[];
}

export interface ResumeEducationEntry {
  credential: string;
  school: string;
  location: string;
  end_date?: string;
}

export interface ResumeCertificationEntry {
  program: string;
  organization: string;
  year: string;
}

export interface ResumeProjectEntry {
  name: string;
  meta?: string;
  link?: string;
  description?: string;
  bullets?: string[];
}

export interface ResumeContent {
  personal: ResumePersonal;
  summary: string;
  expertise: {
    professional_label?: string;
    technical_label?: string;
    professional_skills: string[];
    technical_skills: string[];
  };
  experience: ResumeExperienceEntry[];
  education: ResumeEducationEntry[];
  certifications: ResumeCertificationEntry[];
  earlier_experience: ResumeExperienceEntry[];
  projects: ResumeProjectEntry[];
  hidden_sections: string[];
  section_order: string[];
}

export interface ResumeDocumentIndex {
  id: string;
  display_name: string;
  canonical_path: string;
  linked_opportunity_id?: string | null;
  template_style: string;
  latest_pdf_path?: string | null;
  file_hash: string;
  is_archived: boolean;
  updated_at: string;
}

export interface ResumeDocument extends ResumeDocumentIndex {
  content: ResumeContent;
}

export interface ResumeGenerateResult {
  resume_id: string;
  generated: boolean;
  latest_pdf_path?: string | null;
  pdf_url?: string | null;
  tex_source: string;
  log_excerpt: string;
}
