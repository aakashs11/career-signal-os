"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BriefcaseBusiness,
  BookmarkPlus,
  Building2,
  CalendarClock,
  ExternalLink,
  Landmark,
  MapPin,
  Radar,
  RadioTower,
  RotateCw,
  ScanSearch,
  Search,
  Sparkles,
  Target,
  Workflow
} from "lucide-react";
import { FormEvent, useMemo, useRef, useState } from "react";

import {
  createCompanyLead,
  createSavedSearch,
  importManualOpportunity,
  importOpportunityLink,
  listCompanyLeads,
  listSavedSearches,
  listOpportunities,
  liveSearchOpportunities,
  promoteCompanyLead,
  runSavedSearch,
  saveLiveSearchResult,
  scanOpportunities
} from "@/lib/api";
import {
  compactText,
  confidenceLabel,
  formatDateTime,
  queueStageLabel,
  titleCase,
  verdictTone
} from "@/lib/format";
import type {
  CompanyLead,
  LiveJobResult,
  NewsSignalLink,
  Opportunity,
  OpportunityLiveSearchResult,
  QueueStage,
  RedditSignalResult,
  SavedSearch,
  SourceDiscoveryLink
} from "@/lib/types";
import { OpportunityDrawer } from "@/components/opportunity-drawer";
import { SignalGraph, type SignalGraphAction } from "@/components/signal-graph";
import { Skeleton } from "@/components/skeleton";
import { Badge, ExternalJobLink } from "@/components/ui";

const STAGE_FILTERS: Array<{ key: "all" | QueueStage; label: string }> = [
  { key: "all", label: "All active" },
  { key: "review", label: "Review" },
  { key: "tailor", label: "Tailor" },
  { key: "ready", label: "Ready" },
  { key: "applied", label: "Applied" },
  { key: "interviewing", label: "Interviewing" },
  { key: "closed", label: "Closed" }
];

const SOURCE_FILTERS = [
  { key: "all", label: "All sources" },
  { key: "market_scan", label: "Scanned" },
  { key: "manual_link", label: "Manual" }
] as const;

const DISCOVERY_PRESETS = [
  { label: "AIPM Mumbai", query: "AI product manager", location: "Mumbai", country: "India", remote: false },
  { label: "Vertical AI India", query: "vertical AI product", location: "India", country: "India", remote: false },
  { label: "AI Product Berlin", query: "AI product manager", location: "Berlin", country: "Germany", remote: false },
  { label: "Agents Europe", query: "agent workflows product", location: "Europe", country: "", remote: true },
  { label: "LLM Platform Germany", query: "LLM platform product manager", location: "Germany", country: "Germany", remote: false },
  { label: "AI Ops Norway", query: "AI operations product", location: "Norway", country: "Norway", remote: false }
] as const;

type DiscoveryPreset = {
  id?: string;
  label: string;
  query: string;
  location?: string | null;
  country?: string | null;
  remote: boolean;
  max_results?: number;
  last_run_at?: string | null;
  last_result_count?: number;
  last_run_status?: string | null;
  run_count?: number;
};

const COUNTRY_PORTALS = [
  {
    country: "Europe-wide",
    cities: "Cross-country search",
    note: "Use first when you want one official European mobility surface.",
    portals: [
      { label: "EURES", href: "https://eures.europa.eu/jobs_en" },
      { label: "European Online Job Days", href: "https://www.europeanjobdays.eu/en" }
    ]
  },
  {
    country: "Norway",
    cities: "Oslo, Bergen, Trondheim",
    note: "Official vacancies through NAV and Arbeidsplassen.",
    portals: [
      { label: "Arbeidsplassen", href: "https://arbeidsplassen.nav.no/stillinger" },
      { label: "NAV job feed", href: "https://navikt.github.io/pam-stilling-feed/" }
    ]
  },
  {
    country: "Germany",
    cities: "Berlin, Munich, Hamburg",
    note: "Best official starting point for international skilled roles.",
    portals: [
      { label: "Make it in Germany", href: "https://www.make-it-in-germany.com/en/working-in-germany/job-listings" },
      { label: "Federal Employment Agency", href: "https://www.arbeitsagentur.de/jobsuche/" }
    ]
  },
  {
    country: "Sweden",
    cities: "Stockholm, Gothenburg, Malmo",
    note: "Official public job bank and open-data source.",
    portals: [
      { label: "Platsbanken", href: "https://arbetsformedlingen.se/platsbanken/" },
      { label: "APIs and open data", href: "https://arbetsformedlingen.se/other-languages/english-engelska/about-the-website/apis-and-open-data" }
    ]
  },
  {
    country: "Denmark",
    cities: "Copenhagen, Aarhus, Odense",
    note: "International recruitment and English-language guidance.",
    portals: [
      { label: "Workindenmark", href: "https://www.workindenmark.dk/Find-a-job" },
      { label: "Jobnet", href: "https://job.jobnet.dk/CV/FindWork" }
    ]
  },
  {
    country: "Finland",
    cities: "Helsinki, Espoo, Tampere",
    note: "Official job market and Work in Finland guidance.",
    portals: [
      { label: "Job Market Finland", href: "https://tyomarkkinatori.fi/en/personal-customers/vacancies" },
      { label: "Work in Finland", href: "https://www.workinfinland.com/en/open-jobs/" }
    ]
  },
  {
    country: "France",
    cities: "Paris, Lyon, Toulouse",
    note: "Official national job board and public API reference.",
    portals: [
      { label: "France Travail", href: "https://candidat.francetravail.fr/offres/recherche" },
      { label: "Offres d'emploi API", href: "https://www.data.gouv.fr/dataservices/672cf68826b31834a945cefe" }
    ]
  },
  {
    country: "Netherlands",
    cities: "Amsterdam, Rotterdam, Eindhoven",
    note: "Official UWV job search and government work portal.",
    portals: [
      { label: "werk.nl", href: "https://www.werk.nl/werkzoekenden/vacatures/" },
      { label: "Working in the Netherlands", href: "https://www.werk.nl/werkzoekenden/eu/working-netherlands/" }
    ]
  },
  {
    country: "United Kingdom",
    cities: "London, Manchester, Cambridge",
    note: "Official UK government search plus national guidance.",
    portals: [{ label: "Find a job", href: "https://www.gov.uk/find-a-job" }]
  },
  {
    country: "Ireland",
    cities: "Dublin, Cork, Galway",
    note: "Official public employment search.",
    portals: [{ label: "JobsIreland", href: "https://jobsireland.ie/" }]
  },
  {
    country: "Switzerland",
    cities: "Zurich, Geneva, Lausanne",
    note: "Official Swiss job-room surface.",
    portals: [{ label: "Job-Room", href: "https://www.job-room.ch/" }]
  },
  {
    country: "Austria",
    cities: "Vienna, Graz, Linz",
    note: "Official AMS job search.",
    portals: [{ label: "AMS eJob-Room", href: "https://jobs.ams.at/public/emps/" }]
  },
  {
    country: "Spain",
    cities: "Madrid, Barcelona, Valencia",
    note: "Official public employment search.",
    portals: [{ label: "Empleate", href: "https://www.empleate.gob.es/empleo/" }]
  },
  {
    country: "Portugal",
    cities: "Lisbon, Porto, Braga",
    note: "Official IEFP job search.",
    portals: [{ label: "IEFP", href: "https://iefponline.iefp.pt/IEFP/pesquisas/search.do" }]
  },
  {
    country: "Italy",
    cities: "Milan, Rome, Turin",
    note: "Official national work portal.",
    portals: [{ label: "Cliclavoro", href: "https://www.cliclavoro.gov.it/" }]
  },
  {
    country: "Poland",
    cities: "Warsaw, Krakow, Wroclaw",
    note: "Official central job offer database.",
    portals: [{ label: "Praca.gov.pl", href: "https://oferty.praca.gov.pl/portal/index.cbop" }]
  },
  {
    country: "Estonia",
    cities: "Tallinn, Tartu",
    note: "Official Estonian public jobs surface.",
    portals: [{ label: "Tootukassa", href: "https://www.tootukassa.ee/en/jobs" }]
  },
  {
    country: "India",
    cities: "Mumbai, Bengaluru, Delhi NCR",
    note: "Official national career service job search.",
    portals: [{ label: "National Career Service", href: "https://www.ncs.gov.in/job-seeker/Pages/Search.aspx" }]
  }
] as const;

function sourceLabel(item: Opportunity) {
  if (item.source_kind === "market_scan") {
    return item.source_vendor ? titleCase(item.source_vendor) : "Scanned";
  }
  if (item.source_vendor === "manual") return "Pasted JD";
  return "Link import";
}

function validExternalUrl(value: string | null | undefined) {
  return Boolean(value?.startsWith("http://") || value?.startsWith("https://"));
}

function actionLabel(item: Opportunity) {
  if (item.queue_stage === "ready") return "Apply";
  if (item.queue_stage === "tailor") return "Tailor";
  if (item.queue_stage === "applied") return "Applied";
  if (item.queue_stage === "interviewing") return "Interview";
  if (item.queue_stage === "closed") return "Closed";
  return item.analysis_status === "running" || item.analysis_status === "pending" ? "Reviewing" : "Review";
}

function locationLabel(item: Opportunity) {
  return [item.location || "Location pending", item.work_mode ? titleCase(item.work_mode) : null]
    .filter(Boolean)
    .join(" / ");
}

function stageTone(value: QueueStage | undefined) {
  if (value === "ready" || value === "applied" || value === "interviewing") return "positive";
  if (value === "tailor" || value === "review") return "warning";
  if (value === "closed") return "negative";
  return "neutral";
}

function OpportunityQueueRow({
  item,
  onOpen
}: {
  item: Opportunity;
  onOpen: (opportunityId: string) => void;
}) {
  const reviewing = item.analysis_status === "pending" || item.analysis_status === "running";
  const profile = item.role_family_label || (item.fit_verdict ? compactText(item.fit_verdict) : "Unreviewed");

  return (
    <article className="queue-row">
      <button type="button" className="queue-row-main" onClick={() => onOpen(item.id)}>
        <div className="queue-row-score" aria-hidden="true">
          <strong>{item.scan_score != null ? Math.round(item.scan_score) : confidenceLabel(item.confidence)}</strong>
          <span>{item.scan_score != null ? "scan" : "fit"}</span>
        </div>
        <div className="queue-row-body">
          <div className="queue-row-head">
            <div className="row-title-block">
              <p className="eyebrow">{item.company_name}</p>
              <strong className="row-title-link">{item.title}</strong>
            </div>
            <Badge tone={stageTone(item.queue_stage)}>{actionLabel(item)}</Badge>
          </div>
          <p className="queue-row-subtitle">
            {locationLabel(item)} · {sourceLabel(item)}
          </p>
          <div className="queue-row-signals">
            <span>{profile}</span>
            {(item.industry_tags ?? []).slice(0, 2).map((tag) => (
              <span key={tag}>{compactText(tag)}</span>
            ))}
            {reviewing ? <span>Analysis running</span> : null}
          </div>
        </div>
      </button>
      <div className="queue-row-side">
        <span className="queue-updated">{formatDateTime(item.updated_at)}</span>
        {validExternalUrl(item.resolved_source_url) ? (
          <ExternalJobLink href={item.resolved_source_url as string} label="Open" />
        ) : null}
      </div>
    </article>
  );
}

function LiveJobResultRow({
  item,
  onSave,
  saving
}: {
  item: LiveJobResult;
  onSave: (item: LiveJobResult) => void;
  saving: boolean;
}) {
  const canOpen = validExternalUrl(item.url);
  return (
    <article className="live-result-row">
      <div className="live-job-main">
        <div className="live-job-kicker">
          <span className="live-company-label">
            <Building2 size={13} aria-hidden />
            {item.company}
          </span>
          {item.posted_at ? (
            <span className="live-age-label">
              <CalendarClock size={13} aria-hidden />
              {item.posted_at}
            </span>
          ) : null}
        </div>
        <strong className="live-job-title">{item.title}</strong>
        <div className="live-job-meta" aria-label="Job metadata">
          {item.location ? (
            <span className="live-meta-chip location">
              <MapPin size={13} aria-hidden />
              {item.location}
            </span>
          ) : null}
          {item.source ? (
            <span className="live-meta-chip source">
              <RadioTower size={13} aria-hidden />
              {item.source}
            </span>
          ) : null}
        </div>
        {item.description ? (
          <details className="live-result-preview">
            <summary>Preview JD</summary>
            <p>{item.description}</p>
          </details>
        ) : null}
      </div>
      <div className="live-result-actions">
        <button type="button" disabled={!canOpen || saving} onClick={() => onSave(item)}>
          {saving ? "Saving..." : "Save"}
        </button>
        {canOpen ? (
          <>
            <a className="open-current-link" href={item.url} target="_blank" rel="noopener noreferrer">
              Open
            </a>
            <CopyUrlButton url={item.url} />
          </>
        ) : null}
      </div>
    </article>
  );
}

function CopyUrlButton({ url }: { url: string }) {
  const [copied, setCopied] = useState(false);

  async function onCopy() {
    try {
      await navigator.clipboard.writeText(url);
    } catch {
      return;
    }
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  }

  return (
    <button type="button" className="copy-link-button" onClick={onCopy}>
      {copied ? "Copied" : "Copy URL"}
    </button>
  );
}

function RedditSignalRow({
  item,
  onSaveLead,
  savingLead
}: {
  item: RedditSignalResult;
  onSaveLead: (item: RedditSignalResult) => void;
  savingLead: boolean;
}) {
  return (
    <article className="live-signal-row">
      <div>
        <strong>{item.title}</strong>
        <p className="muted">
          {item.subreddit} / {item.score} score / {item.comments} comments
        </p>
        {item.snippet ? (
          <details className="live-result-preview">
            <summary>Preview signal</summary>
            <p>{item.snippet}</p>
          </details>
        ) : null}
      </div>
      <div className="live-result-actions">
        <button
          type="button"
          aria-label={`Save lead from ${item.title}`}
          disabled={savingLead}
          onClick={() => onSaveLead(item)}
        >
          {savingLead ? "Saving..." : "Save lead"}
        </button>
        <a className="open-current-link" href={item.url} target="_blank" rel="noopener noreferrer">
          Open
        </a>
        <CopyUrlButton url={item.url} />
      </div>
    </article>
  );
}

function SignalLinkRow({
  item,
  onSaveLead,
  savingLead
}: {
  item: NewsSignalLink;
  onSaveLead: (item: NewsSignalLink) => void;
  savingLead: boolean;
}) {
  return (
    <article className="signal-link-row with-actions">
      <a href={item.url} target="_blank" rel="noopener noreferrer">
        <strong>{item.source}</strong>
        <span>{item.coverage}</span>
      </a>
      <button
        type="button"
        aria-label={`Save lead from ${item.source}`}
        disabled={savingLead}
        onClick={() => onSaveLead(item)}
      >
        {savingLead ? "Saving..." : "Save lead"}
      </button>
    </article>
  );
}

function SourceDiscoveryRow({ item }: { item: SourceDiscoveryLink }) {
  return (
    <article className="signal-link-row with-actions">
      <a href={item.url} target="_blank" rel="noopener noreferrer">
        <strong>{item.source}</strong>
        <span>{item.coverage}</span>
      </a>
      <CopyUrlButton url={item.url} />
    </article>
  );
}

function CompanyLeadRow({
  lead,
  promoting,
  onPromote
}: {
  lead: CompanyLead;
  promoting: boolean;
  onPromote: (lead: CompanyLead, payload: { title: string; job_url: string; location?: string }) => void;
}) {
  const [draft, setDraft] = useState({ title: "", job_url: "", location: "" });
  const promoted = lead.status === "promoted" || Boolean(lead.opportunity_id);

  return (
    <article className="company-lead-row">
      <div className="company-lead-body">
        <div className="queue-row-head">
          <div className="row-title-block">
            <p className="eyebrow">{titleCase(lead.source_type)}</p>
            <strong>{lead.company_name}</strong>
          </div>
          <Badge tone={promoted ? "positive" : lead.status === "researching" ? "warning" : "neutral"}>
            {titleCase(lead.status)}
          </Badge>
        </div>
        <p className="muted">{lead.signal_title}</p>
        {lead.signal_summary ? <p>{compactText(lead.signal_summary)}</p> : null}
        <div className="queue-row-signals">
          <span>{Math.round(lead.confidence * 100)} confidence</span>
          {lead.career_page_url ? <span>Career page saved</span> : null}
          {lead.last_checked_at ? <span>Checked {formatDateTime(lead.last_checked_at)}</span> : null}
        </div>
      </div>
      <div className="company-lead-actions">
        <a className="open-current-link" href={lead.source_url} target="_blank" rel="noopener noreferrer">
          Open signal
        </a>
        {!promoted ? (
          <form
            className="company-lead-promote-form"
            onSubmit={(event) => {
              event.preventDefault();
              if (!draft.title.trim() || !draft.job_url.trim()) return;
              onPromote(lead, {
                title: draft.title.trim(),
                job_url: draft.job_url.trim(),
                location: draft.location.trim() || undefined
              });
            }}
          >
            <input
              aria-label={`Role title for ${lead.company_name}`}
              value={draft.title}
              onChange={(event) => setDraft((current) => ({ ...current, title: event.target.value }))}
              placeholder="Role title"
              required
            />
            <input
              aria-label={`Role URL for ${lead.company_name}`}
              value={draft.job_url}
              onChange={(event) => setDraft((current) => ({ ...current, job_url: event.target.value }))}
              placeholder="Role URL"
              type="url"
              required
            />
            <input
              aria-label={`Role location for ${lead.company_name}`}
              value={draft.location}
              onChange={(event) => setDraft((current) => ({ ...current, location: event.target.value }))}
              placeholder="Location"
            />
            <button type="submit" disabled={promoting}>
              {promoting ? "Promoting..." : `Promote ${lead.company_name}`}
            </button>
          </form>
        ) : null}
      </div>
    </article>
  );
}

export function LibraryPage() {
  const queryClient = useQueryClient();
  const liveSearchSectionRef = useRef<HTMLElement | null>(null);
  const roleInputRef = useRef<HTMLInputElement | null>(null);
  const countryPortalDetailsRef = useRef<HTMLElement | null>(null);
  const queueSearchRef = useRef<HTMLInputElement | null>(null);
  const queueListRef = useRef<HTMLElement | null>(null);
  const [search, setSearch] = useState("");
  const [liveDraft, setLiveDraft] = useState({
    query: "AI product manager",
    location: "Mumbai",
    country: "",
    remote: false,
    max_results: 20
  });
  const [linkUrl, setLinkUrl] = useState("");
  const [manualDraft, setManualDraft] = useState({
    title: "",
    company_name: "",
    location: "",
    source_url: "",
    job_description: ""
  });
  const [selectedOpportunityId, setSelectedOpportunityId] = useState<string | null>(null);
  const [stageFilter, setStageFilter] = useState<"all" | QueueStage>("all");
  const [sourceFilter, setSourceFilter] = useState<(typeof SOURCE_FILTERS)[number]["key"]>("all");
  const [templatesOpen, setTemplatesOpen] = useState(false);
  const [secondaryToolsOpen, setSecondaryToolsOpen] = useState(false);
  const [activeLiveSearchResult, setActiveLiveSearchResult] = useState<OpportunityLiveSearchResult | null>(null);

  const opportunitiesQuery = useQuery({
    queryKey: ["opportunities", search, sourceFilter],
    queryFn: () =>
      listOpportunities({
        q: search || undefined,
        source_kind: sourceFilter === "all" ? undefined : sourceFilter,
        page_size: 100
      }),
    refetchInterval: (query) => {
      const items = query.state.data?.items ?? [];
      return items.some((item) => item.analysis_status === "pending" || item.analysis_status === "running")
        ? 2500
        : false;
    }
  });

  const savedSearchesQuery = useQuery({
    queryKey: ["saved-searches"],
    queryFn: listSavedSearches
  });

  const companyLeadsQuery = useQuery({
    queryKey: ["company-leads"],
    queryFn: listCompanyLeads
  });

  const importMutation = useMutation({
    mutationFn: () => importOpportunityLink(linkUrl),
    onSuccess: async (result) => {
      setLinkUrl("");
      setSelectedOpportunityId(result.opportunity_id);
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
    }
  });

  const manualImportMutation = useMutation({
    mutationFn: () =>
      importManualOpportunity({
        ...manualDraft
      }),
    onSuccess: async (result) => {
      setManualDraft({
        title: "",
        company_name: "",
        location: "",
        source_url: "",
        job_description: ""
      });
      setSelectedOpportunityId(result.opportunity_id);
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
    }
  });

  const scanMutation = useMutation({
    mutationFn: () => scanOpportunities(),
    onSuccess: async () => {
      setSecondaryToolsOpen(true);
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
    }
  });

  const liveSearchMutation = useMutation({
    mutationFn: liveSearchOpportunities,
    onSuccess: (result) => setActiveLiveSearchResult(result)
  });
  const createSavedSearchMutation = useMutation({
    mutationFn: createSavedSearch,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["saved-searches"] });
    }
  });
  const runSavedSearchMutation = useMutation({
    mutationFn: runSavedSearch,
    onSuccess: async (payload) => {
      const savedSearch = payload.saved_search;
      setLiveDraft({
        query: savedSearch.query,
        location: savedSearch.location ?? "",
        country: savedSearch.country ?? "",
        remote: savedSearch.remote,
        max_results: savedSearch.max_results
      });
      setActiveLiveSearchResult(payload.result);
      await queryClient.invalidateQueries({ queryKey: ["saved-searches"] });
    }
  });
  const createCompanyLeadMutation = useMutation({
    mutationFn: createCompanyLead,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["company-leads"] });
    }
  });
  const promoteCompanyLeadMutation = useMutation({
    mutationFn: ({ leadId, payload }: { leadId: string; payload: { title: string; job_url: string; location?: string } }) =>
      promoteCompanyLead(leadId, payload),
    onSuccess: async (result) => {
      setSelectedOpportunityId(result.opportunity_id);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["company-leads"] }),
        queryClient.invalidateQueries({ queryKey: ["opportunities"] })
      ]);
    }
  });
  const saveLiveResultMutation = useMutation({
    mutationFn: (item: LiveJobResult) =>
      saveLiveSearchResult({
        title: item.title,
        company: item.company,
        location: item.location,
        source: item.source,
        url: item.url,
        posted_at: item.posted_at,
        description: item.description
      }),
    onSuccess: async (result) => {
      setSelectedOpportunityId(result.opportunity_id);
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
    }
  });

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!linkUrl) return;
    await importMutation.mutateAsync();
  }

  async function onManualSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!manualDraft.title || !manualDraft.company_name || !manualDraft.job_description) {
      return;
    }
    await manualImportMutation.mutateAsync();
  }

  async function onLiveSearchSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!liveDraft.query.trim()) return;
    await liveSearchMutation.mutateAsync(liveDraft);
  }

  const items = useMemo(() => {
    const nextItems = opportunitiesQuery.data?.items ?? [];
    const filtered =
      stageFilter === "all"
        ? nextItems.filter((item) => item.queue_stage !== "closed")
        : nextItems.filter((item) => item.queue_stage === stageFilter);
    return [...filtered].sort((a, b) => {
      const scoreDelta = (b.scan_score ?? -1) - (a.scan_score ?? -1);
      if (scoreDelta !== 0) return scoreDelta;
      return new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime();
    });
  }, [opportunitiesQuery.data?.items, stageFilter]);

  const stats = useMemo(() => {
    const nextItems = opportunitiesQuery.data?.items ?? [];
    return {
      visible: items.length,
      scanned: nextItems.filter((item) => item.source_kind === "market_scan").length,
      ready: nextItems.filter((item) => item.queue_stage === "ready" || item.queue_stage === "tailor").length,
      applied: nextItems.filter((item) => item.queue_stage === "applied" || item.queue_stage === "interviewing").length
    };
  }, [items.length, opportunitiesQuery.data?.items]);

  const discoveryPresets = useMemo<DiscoveryPreset[]>(() => {
    if (savedSearchesQuery.data?.length) {
      return savedSearchesQuery.data;
    }
    return DISCOVERY_PRESETS.map((preset) => ({ ...preset, max_results: 20 }));
  }, [savedSearchesQuery.data]);

  function applyDiscoveryPreset(preset: DiscoveryPreset) {
    setLiveDraft({
      query: preset.query,
      location: preset.location ?? "",
      country: preset.country ?? "",
      remote: preset.remote,
      max_results: preset.max_results ?? liveDraft.max_results
    });
  }

  function savedSearchLabelFromDraft() {
    const place = liveDraft.location.trim() || liveDraft.country.trim() || (liveDraft.remote ? "Remote" : "Any location");
    return `${liveDraft.query.trim()} - ${place}`;
  }

  async function saveCurrentSearch() {
    if (!liveDraft.query.trim()) return;
    await createSavedSearchMutation.mutateAsync({
      label: savedSearchLabelFromDraft(),
      query: liveDraft.query.trim(),
      location: liveDraft.location,
      country: liveDraft.country,
      remote: liveDraft.remote,
      max_results: liveDraft.max_results
    });
  }

  async function rerunSavedSearch(savedSearch: SavedSearch) {
    applyDiscoveryPreset(savedSearch);
    await runSavedSearchMutation.mutateAsync(savedSearch.id);
  }

  async function saveRedditLead(item: RedditSignalResult) {
    await createCompanyLeadMutation.mutateAsync({
      company_name: compactText(item.title).slice(0, 180),
      signal_title: item.title,
      signal_summary: item.snippet || `${item.subreddit} signal with ${item.score} score and ${item.comments} comments.`,
      source_url: item.url,
      source_type: "reddit",
      confidence: 0.4
    });
  }

  async function saveNewsLead(item: NewsSignalLink) {
    await createCompanyLeadMutation.mutateAsync({
      company_name: compactText(item.coverage || item.source).slice(0, 180),
      signal_title: `${item.source}: ${item.coverage}`,
      signal_summary: item.coverage,
      source_url: item.url,
      source_type: "news",
      confidence: 0.35
    });
  }

  function promoteLead(lead: CompanyLead, payload: { title: string; job_url: string; location?: string }) {
    promoteCompanyLeadMutation.mutate({ leadId: lead.id, payload });
  }

  function scrollToControl(target: HTMLElement | null) {
    target?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function handleSignalGraphSelect(action: SignalGraphAction) {
    if (action === "search") {
      scrollToControl(liveSearchSectionRef.current);
      roleInputRef.current?.focus();
      return;
    }

    if (action === "queue") {
      scrollToControl(queueListRef.current);
      queueSearchRef.current?.focus();
      return;
    }

    if (action === "portals") {
      scrollToControl(countryPortalDetailsRef.current);
      return;
    }

    const nextDraft =
      action === "news"
        ? { ...liveDraft, query: `${liveDraft.query} funding hiring signals` }
        : action === "reddit"
          ? { ...liveDraft, query: `${liveDraft.query} reddit hiring` }
          : liveDraft;

    setLiveDraft(nextDraft);
    scrollToControl(liveSearchSectionRef.current);
    await liveSearchMutation.mutateAsync(nextDraft);
  }

  return (
    <>
      <div className="page-stack">
        <header className="library-command-center">
          <div className="library-command-copy">
            <p className="eyebrow">Applications</p>
            <h1>Review a role before you apply</h1>
            <p className="section-copy">Paste the JD, preserve the evidence, and decide the next action.</p>
          </div>
          <div className="library-header-actions" aria-label="Application actions">
            <button
              type="button"
              className="primary-action"
              disabled={scanMutation.isPending}
              onClick={() => scanMutation.mutate()}
            >
              <ScanSearch size={17} aria-hidden />
              {scanMutation.isPending ? "Scanning" : "Scan ATS"}
            </button>
          </div>
        </header>

        <section className="manual-review-surface">
          <div className="live-search-head">
            <div>
              <p className="eyebrow">Primary workflow</p>
              <h2>Paste a job description</h2>
              <p className="muted">Use this when you already have a role and need a decision-quality review.</p>
            </div>
            <div className="live-search-note">
              <strong>Evidence first</strong>
              <span>One role at a time.</span>
            </div>
          </div>
          <form className="manual-add-form" onSubmit={onManualSubmit}>
            <div className="manual-add-grid">
              <input
                aria-label="Company"
                value={manualDraft.company_name}
                onChange={(event) =>
                  setManualDraft((current) => ({ ...current, company_name: event.target.value }))
                }
                placeholder="Company"
                required
              />
              <input
                aria-label="Role title"
                value={manualDraft.title}
                onChange={(event) =>
                  setManualDraft((current) => ({ ...current, title: event.target.value }))
                }
                placeholder="Role title"
                required
              />
              <input
                aria-label="Location"
                value={manualDraft.location}
                onChange={(event) =>
                  setManualDraft((current) => ({ ...current, location: event.target.value }))
                }
                placeholder="Location"
              />
              <input
                aria-label="Source URL"
                type="url"
                value={manualDraft.source_url}
                onChange={(event) =>
                  setManualDraft((current) => ({ ...current, source_url: event.target.value }))
                }
                placeholder="Source URL"
              />
            </div>
            <textarea
              aria-label="Job description"
              value={manualDraft.job_description}
              onChange={(event) =>
                setManualDraft((current) => ({ ...current, job_description: event.target.value }))
              }
              placeholder="Paste the job description"
              rows={6}
              required
            />
            <div className="manual-add-actions">
              <button type="submit" disabled={manualImportMutation.isPending}>
                <Sparkles size={16} aria-hidden />
                {manualImportMutation.isPending ? "Reviewing..." : "Analyze description"}
              </button>
              {manualImportMutation.error ? (
                <p className="error-message">
                  {manualImportMutation.error instanceof Error
                    ? manualImportMutation.error.message
                    : "Could not analyze this job description."}
                </p>
              ) : null}
            </div>
          </form>
        </section>

        <section className="live-search-surface" ref={liveSearchSectionRef}>
          <div className="live-search-head">
            <div>
              <p className="eyebrow">Live discovery</p>
              <h2>Search live sources</h2>
              <p className="muted">Use this for one role, city, or signal. Save only what looks real.</p>
            </div>
            <div className="live-search-note">
              <strong>No bulk save</strong>
              <span>Review first.</span>
            </div>
          </div>
          <div className="template-tools">
            <button
              type="button"
              className="tool-disclosure-trigger"
              aria-expanded={templatesOpen}
              onClick={() => setTemplatesOpen((current) => !current)}
            >
              <Sparkles size={15} aria-hidden /> Templates
            </button>
            {templatesOpen ? (
              <div className="saved-search-panel" aria-label="Saved search templates">
                <div className="saved-search-actions">
                  <button
                    type="button"
                    className="save-search-button"
                    disabled={!liveDraft.query.trim() || createSavedSearchMutation.isPending}
                    onClick={saveCurrentSearch}
                  >
                    <BookmarkPlus size={14} aria-hidden />
                    {createSavedSearchMutation.isPending ? "Saving search" : "Save current search"}
                  </button>
                </div>
                <div className="preset-rail">
                  {discoveryPresets.map((preset) => (
                    <div className="saved-search-item" key={preset.id ?? preset.label}>
                      <button
                        type="button"
                        className="saved-search-template"
                        aria-label={preset.label}
                        onClick={() => applyDiscoveryPreset(preset)}
                      >
                        <strong>{preset.label}</strong>
                        <span>
                          {preset.location || preset.country || (preset.remote ? "Remote" : "Any location")}
                        </span>
                        {preset.id ? (
                          <span>{preset.last_run_at ? formatDateTime(preset.last_run_at) : "Never run"}</span>
                        ) : null}
                        {preset.last_result_count != null ? <span>{preset.last_result_count} last</span> : null}
                      </button>
                      {preset.id ? (
                        <button
                          type="button"
                          className="saved-search-run"
                          aria-label={`Run ${preset.label}`}
                          disabled={runSavedSearchMutation.isPending}
                          onClick={() => rerunSavedSearch(preset as SavedSearch)}
                        >
                          <RotateCw size={14} aria-hidden />
                          Run
                        </button>
                      ) : null}
                    </div>
                  ))}
                </div>
                {savedSearchesQuery.error ? (
                  <p className="error-message">
                    {savedSearchesQuery.error instanceof Error
                      ? savedSearchesQuery.error.message
                      : "Could not load saved searches."}
                  </p>
                ) : null}
                {createSavedSearchMutation.error ? (
                  <p className="error-message">
                    {createSavedSearchMutation.error instanceof Error
                      ? createSavedSearchMutation.error.message
                      : "Could not save this search."}
                  </p>
                ) : null}
              </div>
            ) : null}
          </div>
          <form className="live-search-form" onSubmit={onLiveSearchSubmit}>
            <label htmlFor="live-role-query">
              <span>Role or signal</span>
              <input
                id="live-role-query"
                ref={roleInputRef}
                value={liveDraft.query}
                onChange={(event) => setLiveDraft((current) => ({ ...current, query: event.target.value }))}
                placeholder="AI PM, vertical AI, LLM platform, startup hiring"
                required
              />
            </label>
            <label htmlFor="live-location">
              <span>City or region</span>
              <input
                id="live-location"
                value={liveDraft.location}
                onChange={(event) => setLiveDraft((current) => ({ ...current, location: event.target.value }))}
                placeholder="Mumbai, Berlin, Norway, Remote Europe"
              />
            </label>
            <label htmlFor="live-country">
              <span>Country</span>
              <input
                id="live-country"
                value={liveDraft.country}
                onChange={(event) => setLiveDraft((current) => ({ ...current, country: event.target.value }))}
                placeholder="Optional"
              />
            </label>
            <label htmlFor="live-depth">
              <span>Depth</span>
              <select
                id="live-depth"
                value={liveDraft.max_results}
                onChange={(event) =>
                  setLiveDraft((current) => ({ ...current, max_results: Number(event.target.value) }))
                }
              >
                <option value={10}>10 jobs</option>
                <option value={20}>20 jobs</option>
                <option value={30}>30 jobs</option>
                <option value={50}>50 jobs</option>
              </select>
            </label>
            <label className="live-checkbox" htmlFor="live-remote">
              <input
                id="live-remote"
                type="checkbox"
                checked={liveDraft.remote}
                onChange={(event) => setLiveDraft((current) => ({ ...current, remote: event.target.checked }))}
              />
              Remote
            </label>
            <button type="submit" disabled={liveSearchMutation.isPending || runSavedSearchMutation.isPending}>
              <Search size={17} aria-hidden />
              {liveSearchMutation.isPending ? "Searching..." : "Live search"}
            </button>
          </form>
          {liveSearchMutation.error || runSavedSearchMutation.error ? (
            <p className="error-message">
              {liveSearchMutation.error instanceof Error
                ? liveSearchMutation.error.message
                : runSavedSearchMutation.error instanceof Error
                  ? runSavedSearchMutation.error.message
                : "Could not run live search."}
            </p>
          ) : null}
          {activeLiveSearchResult ? (
            <div className="live-search-results">
              <div className="live-status-row">
                <span>Source status</span>
                {activeLiveSearchResult.source_status.map((status) => (
                  <Badge key={status.source} tone={status.status === "ok" ? "positive" : "warning"}>
                    {status.source}: {status.status}
                  </Badge>
                ))}
              </div>
              <section className="live-result-section primary">
                <div className="live-section-head">
                  <h3>Job portal results</h3>
                  <span>{activeLiveSearchResult.job_results.length} returned</span>
                </div>
                <div className="live-result-list">
                  {activeLiveSearchResult.job_results.length ? (
                    activeLiveSearchResult.job_results.map((item) => (
                      <LiveJobResultRow
                        key={`${item.company}-${item.title}-${item.url}`}
                        item={item}
                        saving={saveLiveResultMutation.isPending && saveLiveResultMutation.variables?.url === item.url}
                        onSave={(result) => saveLiveResultMutation.mutate(result)}
                      />
                    ))
                  ) : (
                    <p className="muted">No live job results returned from the configured API.</p>
                  )}
                </div>
                {saveLiveResultMutation.error ? (
                  <p className="error-message">
                    {saveLiveResultMutation.error instanceof Error
                      ? saveLiveResultMutation.error.message
                      : "Could not save this live result."}
                  </p>
                ) : null}
              </section>
              <section className="live-result-section">
                <div className="live-section-head">
                  <h3>Official country portals</h3>
                  <span>{activeLiveSearchResult.official_portals.length} links</span>
                </div>
                <div className="signal-link-grid">
                  {activeLiveSearchResult.official_portals.map((item) => (
                    <a
                      className="signal-link-row"
                      href={item.search_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      key={`${item.country}-${item.source}`}
                    >
                      <strong>
                        {item.country}: {item.source}
                      </strong>
                      <span>{item.coverage}</span>
                    </a>
                  ))}
                </div>
              </section>
              <section className="live-result-section">
                <div className="live-section-head">
                  <h3>Expanded search area</h3>
                  <span>{activeLiveSearchResult.source_links.length} links</span>
                </div>
                <div className="signal-link-grid">
                  {activeLiveSearchResult.source_links.map((item) => (
                    <SourceDiscoveryRow key={`${item.source}-${item.url}`} item={item} />
                  ))}
                </div>
              </section>
              <section className="live-result-section">
                <div className="live-section-head">
                  <h3>Reddit signals</h3>
                  <span>{activeLiveSearchResult.reddit_signals.length} posts</span>
                </div>
                <div className="live-result-list compact">
                  {activeLiveSearchResult.reddit_signals.length ? (
                    activeLiveSearchResult.reddit_signals.map((item) => (
                      <RedditSignalRow
                        key={item.url}
                        item={item}
                        savingLead={
                          createCompanyLeadMutation.isPending &&
                          createCompanyLeadMutation.variables?.source_url === item.url
                        }
                        onSaveLead={saveRedditLead}
                      />
                    ))
                  ) : (
                    <p className="muted">No Reddit posts returned. Use the signal links below if Reddit rate-limits the fetch.</p>
                  )}
                </div>
              </section>
              <section className="live-result-section">
                <div className="live-section-head">
                  <h3>News and community signal links</h3>
                  <span>{activeLiveSearchResult.news_signals.length} links</span>
                </div>
                <div className="signal-link-grid">
                  {activeLiveSearchResult.news_signals.map((item) => (
                    <SignalLinkRow
                      key={`${item.source}-${item.url}`}
                      item={item}
                      savingLead={
                        createCompanyLeadMutation.isPending &&
                        createCompanyLeadMutation.variables?.source_url === item.url
                      }
                      onSaveLead={saveNewsLead}
                    />
                  ))}
                </div>
              </section>
              {createCompanyLeadMutation.error ? (
                <p className="error-message">
                  {createCompanyLeadMutation.error instanceof Error
                    ? createCompanyLeadMutation.error.message
                    : "Could not save this company lead."}
                </p>
              ) : null}
            </div>
          ) : null}
        </section>

        <section
          className="secondary-tools"
          aria-label="Secondary tools"
        >
          <button
            type="button"
            className="tool-disclosure-trigger"
            aria-expanded={secondaryToolsOpen}
            onClick={() => setSecondaryToolsOpen((current) => !current)}
          >
            <Workflow size={16} aria-hidden /> More tools
          </button>
          {secondaryToolsOpen ? (
            <>
              {scanMutation.data ? (
                <div className="scan-result-strip">
                  <strong>
                    {scanMutation.data.matched_jobs} matched from {scanMutation.data.fetched_jobs} fetched
                  </strong>
                  <span>
                    {scanMutation.data.created} new, {scanMutation.data.updated} updated,{" "}
                    {scanMutation.data.skipped} skipped
                  </span>
                  {scanMutation.data.errors.length ? (
                    <span>{scanMutation.data.errors.length} source errors</span>
                  ) : null}
                </div>
              ) : null}
              {scanMutation.error ? (
                <p className="error-message">
                  {scanMutation.error instanceof Error ? scanMutation.error.message : "Could not scan sources."}
                </p>
              ) : null}
              <div className="secondary-tool-block">
                <h3>
                  <Building2 size={17} aria-hidden /> Company leads
                </h3>
                {companyLeadsQuery.data?.length ? (
                  <div className="company-lead-list">
                    {companyLeadsQuery.data.map((lead) => (
                      <CompanyLeadRow
                        key={lead.id}
                        lead={lead}
                        promoting={
                          promoteCompanyLeadMutation.isPending &&
                          promoteCompanyLeadMutation.variables?.leadId === lead.id
                        }
                        onPromote={promoteLead}
                      />
                    ))}
                  </div>
                ) : (
                  <p className="muted">Save weak Reddit or news signals here before turning them into opportunities.</p>
                )}
                {companyLeadsQuery.error ? (
                  <p className="error-message">
                    {companyLeadsQuery.error instanceof Error
                      ? companyLeadsQuery.error.message
                      : "Could not load company leads."}
                  </p>
                ) : null}
                {promoteCompanyLeadMutation.error ? (
                  <p className="error-message">
                    {promoteCompanyLeadMutation.error instanceof Error
                      ? promoteCompanyLeadMutation.error.message
                      : "Could not promote this company lead."}
                  </p>
                ) : null}
              </div>
              <div className="secondary-tool-block">
                <h3>Workflow shortcuts</h3>
                <SignalGraph onSelect={handleSignalGraphSelect} />
              </div>
              <div className="queue-commandbar">
                <div className="queue-search-field">
                  <label htmlFor="application-search">Saved queue search</label>
                  <input
                    id="application-search"
                    ref={queueSearchRef}
                    aria-label="Search applications"
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    placeholder="AI PM Berlin, vertical AI, agent workflows"
                    className="search-input"
                  />
                </div>
                <div className="queue-filter-grid">
                  <label>
                    Source
                    <select
                      value={sourceFilter}
                      onChange={(event) =>
                        setSourceFilter(event.target.value as (typeof SOURCE_FILTERS)[number]["key"])
                      }
                    >
                      {SOURCE_FILTERS.map((filter) => (
                        <option key={filter.key} value={filter.key}>
                          {filter.label}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Stage
                    <select
                      value={stageFilter}
                      onChange={(event) => setStageFilter(event.target.value as "all" | QueueStage)}
                    >
                      {STAGE_FILTERS.map((filter) => (
                        <option key={filter.key} value={filter.key}>
                          {filter.label}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
              </div>

              <section className="country-portal-details" ref={countryPortalDetailsRef}>
                <h3>
                  <Landmark size={17} aria-hidden /> Country portals
                </h3>
                <div className="country-portal-grid">
                  {COUNTRY_PORTALS.map((item) => (
                    <article className="country-portal-row" key={item.country}>
                      <div>
                        <strong>{item.country}</strong>
                        <span>{item.cities}</span>
                      </div>
                      <p>{item.note}</p>
                      <div className="country-portal-links">
                        {item.portals.map((portal) => (
                          <a key={portal.href} href={portal.href} target="_blank" rel="noopener noreferrer">
                            {portal.label}
                          </a>
                        ))}
                      </div>
                    </article>
                  ))}
                </div>
              </section>

              <section className="library-add-details">
                <h3>
                  <BriefcaseBusiness size={17} aria-hidden /> Import by URL
                </h3>
                <div className="library-add-grid single">
                  <form className="queue-addbar" onSubmit={onSubmit}>
                    <label htmlFor="job-link">Import by URL</label>
                    <div className="queue-addbar-inline">
                      <input
                        id="job-link"
                        type="url"
                        value={linkUrl}
                        onChange={(event) => setLinkUrl(event.target.value)}
                        placeholder="Paste a public job link"
                        required
                      />
                      <button type="submit" disabled={importMutation.isPending}>
                        <ExternalLink size={16} aria-hidden />
                        {importMutation.isPending ? "Checking..." : "Add link"}
                      </button>
                    </div>
                    {importMutation.error ? (
                      <p className="error-message">
                        {importMutation.error instanceof Error ? importMutation.error.message : "Could not add this link."}
                      </p>
                    ) : null}
                  </form>
                </div>
              </section>
            </>
          ) : null}
        </section>

        {opportunitiesQuery.isError ? (
          <section className="setup-callout" role="alert">
            <div>
              <p className="eyebrow">Setup check</p>
              <h3>Opportunity API is not reachable</h3>
              <p>
                Start the full stack with <code>./scripts/run_local.sh dev</code>, then confirm{" "}
                <code>NEXT_PUBLIC_API_BASE_URL</code> points at the API origin.
              </p>
            </div>
          </section>
        ) : null}

        <div className="queue-list-header">
          <div>
            <p className="eyebrow">Saved opportunities</p>
            <h2>
              <Target size={20} aria-hidden /> Decision queue
            </h2>
            <p className="muted">Saved roles only.</p>
          </div>
          <div className="queue-summary-strip" aria-label="Queue summary">
            <span>
              <Search size={13} aria-hidden /> {stats.visible} visible
            </span>
            <span>
              <Radar size={13} aria-hidden /> {stats.scanned} scanned
            </span>
            <span>
              <Target size={13} aria-hidden /> {stats.ready} pursue
            </span>
            <span>
              <Workflow size={13} aria-hidden /> {stats.applied} active
            </span>
          </div>
        </div>

        <section className="queue-list" ref={queueListRef}>
          {opportunitiesQuery.isLoading ? (
            <>
              <Skeleton className="skeleton-card tall" />
              <Skeleton className="skeleton-card tall" />
              <Skeleton className="skeleton-card tall" />
            </>
          ) : opportunitiesQuery.isError ? (
            <div className="empty-state">
              <h3>Queue unavailable</h3>
              <p>Fix the API connection above, then refresh this view.</p>
            </div>
          ) : items.length ? (
            items.map((item) => (
              <OpportunityQueueRow key={item.id} item={item} onOpen={setSelectedOpportunityId} />
            ))
          ) : (
            <div className="empty-state">
              <h3>No saved opportunities yet</h3>
              <p>Paste a job description above to create the first decision record.</p>
            </div>
          )}
        </section>
      </div>

      <OpportunityDrawer
        opportunityId={selectedOpportunityId}
        open={Boolean(selectedOpportunityId)}
        onClose={() => setSelectedOpportunityId(null)}
      />
    </>
  );
}
