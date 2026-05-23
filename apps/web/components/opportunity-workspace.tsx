"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";

import { attachResume, getOpportunity, listResumes, opportunityEventsUrl, patchOpportunity } from "@/lib/api";
import { compactText, formatDateTime, formatPercent, titleCase, verdictTone } from "@/lib/format";
import { ApplicationStatus, OpportunityEvent } from "@/lib/types";
import { Badge, ExternalJobLink, SectionIntro } from "@/components/ui";
import { Skeleton } from "@/components/skeleton";
import { StatusStepper } from "@/components/status-stepper";

const ANALYSIS_STEPS = [
  { key: "queued", label: "Queued", description: "Waiting to start." },
  { key: "classify_fetch", label: "Fetch source", description: "Classify the link and retrieve the page." },
  { key: "normalize_posting", label: "Normalize job", description: "Extract the role into structured fields." },
  { key: "heuristic_checks", label: "Scan risks", description: "Detect timezone, support, and client-facing risks." },
  { key: "council_deliberation", label: "Fit review", description: "Review the role and prepare the recommendation." },
  { key: "finalize", label: "Finalize", description: "Publish verdict, personas, and next action." }
] as const;

type WorkspaceTab = "overview" | "fit" | "evidence" | "resume" | "apply" | "history";

export function OpportunityWorkspace({ opportunityId }: { opportunityId: string }) {
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<WorkspaceTab>("overview");
  const [applyDraft, setApplyDraft] = useState<{
    notes: string;
    nextStep: string;
    applicationStatus: ApplicationStatus;
  } | null>(null);
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [eventState, setEventState] = useState<OpportunityEvent | null>(null);

  const detailQuery = useQuery({
    queryKey: ["opportunity", opportunityId],
    queryFn: () => getOpportunity(opportunityId)
  });
  const resumesQuery = useQuery({
    queryKey: ["resumes"],
    queryFn: listResumes
  });

  useEffect(() => {
    const status = detailQuery.data?.link_analysis?.status;
    if (!status || !["pending", "running"].includes(status)) {
      return;
    }
    const source = new EventSource(opportunityEventsUrl(opportunityId));
    source.addEventListener("update", (event) => {
      const payload = JSON.parse((event as MessageEvent<string>).data) as OpportunityEvent;
      setEventState(payload);
      void queryClient.invalidateQueries({ queryKey: ["opportunity", opportunityId] });
      void queryClient.invalidateQueries({ queryKey: ["opportunities"] });
      void queryClient.invalidateQueries({ queryKey: ["library-summary"] });
    });
    source.addEventListener("error", () => source.close());
    return () => source.close();
  }, [detailQuery.data?.link_analysis?.status, opportunityId, queryClient]);

  const patchMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) => patchOpportunity(opportunityId, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["opportunity", opportunityId] });
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
    }
  });

  const attachMutation = useMutation({
    mutationFn: (resumeId: string) => attachResume(opportunityId, resumeId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["opportunity", opportunityId] });
      await queryClient.invalidateQueries({ queryKey: ["resumes"] });
    }
  });

  const detail = detailQuery.data;
  const opportunity = detail?.opportunity;
  const analysis = detail?.link_analysis;
  const batchRole = detail?.batch_role;
  const liveEvent =
    analysis?.status && ["pending", "running"].includes(analysis.status) ? eventState : null;
  const progress = liveEvent?.progress_percent ?? analysis?.progress_percent ?? (batchRole ? 100 : 0);
  const stage = liveEvent?.current_stage ?? analysis?.current_stage ?? "completed";
  const status = liveEvent?.status ?? analysis?.status ?? "completed";
  const strengths = analysis?.top_strengths ?? Object.values(batchRole?.dimension_reasoning ?? {}).slice(0, 2);
  const blockers = analysis?.blocking_risks ?? batchRole?.dealbreakers_triggered ?? [];
  const currentApplyDraft = applyDraft ?? {
    notes: detail?.application_record.notes ?? "",
    nextStep: detail?.application_record.next_step ?? "",
    applicationStatus: detail?.application_record.status ?? "not_started"
  };

  async function onSaveApplication(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await patchMutation.mutateAsync({
      notes: currentApplyDraft.notes,
      next_step: currentApplyDraft.nextStep,
      application_status: currentApplyDraft.applicationStatus
    });
  }

  if (detailQuery.isLoading || !detail) {
    return (
      <div className="page-stack">
        <Skeleton className="skeleton-line large" />
        <Skeleton className="skeleton-panel" />
        <Skeleton className="skeleton-card tall" />
      </div>
    );
  }

  const tabs: Array<{ key: WorkspaceTab; label: string }> = [
    { key: "overview", label: "Overview" },
    { key: "fit", label: "Fit" },
    { key: "evidence", label: "Evidence" },
    { key: "resume", label: "Resume" },
    { key: "apply", label: "Apply" },
    { key: "history", label: "History" }
  ];

  return (
    <div className="page-stack">
      <SectionIntro
        eyebrow="Opportunity Workspace"
        title={opportunity?.title ?? "Opportunity"}
        copy={
          opportunity
            ? [opportunity.company_name, opportunity.location || "Location pending"].filter(Boolean).join(" / ")
            : "Review fit, evidence, resume, and next action."
        }
        actions={
          opportunity ? (
            <div className="pill-row">
              {opportunity.fit_verdict ? (
                <Badge tone={verdictTone(opportunity.fit_verdict)}>{compactText(opportunity.fit_verdict)}</Badge>
              ) : null}
              {opportunity.recommended_action ? (
                <Badge tone={verdictTone(opportunity.recommended_action)}>{compactText(opportunity.recommended_action)}</Badge>
              ) : null}
              <Badge>{formatPercent(opportunity.confidence)}</Badge>
            </div>
          ) : null
        }
      />

      <section className="hero-panel split-hero">
        <div className="stack-gap compact">
          <p className="muted">
            {[opportunity?.location || "Location pending", opportunity?.work_mode ? titleCase(opportunity.work_mode) : null]
              .filter(Boolean)
              .join(" • ")}
          </p>
          {opportunity?.resolved_source_url ? <ExternalJobLink href={opportunity.resolved_source_url} /> : null}
          <div className="pill-row">
            <Badge tone="info">{opportunity ? titleCase(opportunity.source_kind) : "Unknown source"}</Badge>
            {opportunity?.source_vendor ? <Badge>{compactText(opportunity.source_vendor)}</Badge> : null}
            {opportunity?.disagreement_level ? <Badge>{titleCase(opportunity.disagreement_level)} dissent</Badge> : null}
          </div>
        </div>
        <div className="meta-grid two-up">
          <div className="summary-card">
            <span>Next action</span>
            <strong>{compactText(opportunity?.recommended_action)}</strong>
          </div>
          <div className="summary-card">
            <span>Resume status</span>
            <strong>{detail.linked_resume ? detail.linked_resume.display_name : "No resume linked"}</strong>
          </div>
        </div>
      </section>

      {analysis ? (
        <section className="panel">
          <div className="toolbar-row tight">
            <div>
              <p className="eyebrow">Live analysis state</p>
                  <h2>{liveEvent?.stage_notes ?? analysis.stage_notes ?? "Analysis status"}</h2>
            </div>
            <div className="pill-row">
              <Badge tone={verdictTone(status)}>{compactText(status)}</Badge>
              <Badge>{Math.round(progress)}%</Badge>
              <Badge>{formatDateTime(analysis.updated_at)}</Badge>
            </div>
          </div>
          <StatusStepper
            steps={ANALYSIS_STEPS as unknown as { key: string; label: string; description: string }[]}
            currentStep={stage}
            progressPercent={progress}
            status={status}
          />
        </section>
      ) : null}

      <section className="tabs-shell">
        <div className="tab-row" role="tablist" aria-label="Opportunity sections">
          {tabs.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`tab-button ${tab === item.key ? "active" : ""}`}
              onClick={() => setTab(item.key)}
            >
              {item.label}
            </button>
          ))}
        </div>

        {tab === "overview" ? (
          <div className="split-layout">
            <article className="panel">
              <h2>Should you pursue this role?</h2>
              <p>{opportunity?.why_fit_summary ?? analysis?.why_fit_summary ?? batchRole?.jd_summary ?? "Summary pending."}</p>
              <div className="pill-row">
                {strengths.map((item) => (
                  <Badge key={item} tone="positive">
                    {item}
                  </Badge>
                ))}
              </div>
            </article>
            <article className="panel warning-panel">
              <h2>Why to be cautious</h2>
              <p>{opportunity?.why_not_summary ?? analysis?.why_not_summary ?? "No explicit blockers recorded yet."}</p>
              <ul>
                {(blockers.length ? blockers : ["No hard blockers published yet."]).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
          </div>
        ) : null}

        {tab === "fit" ? (
          <div className="split-layout">
            <article className="panel">
              <h2>Fit strengths</h2>
              <ul>
                {strengths.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
            <article className="panel">
              <h2>Key questions</h2>
              <ul>
                {(analysis?.key_questions?.length ? analysis.key_questions : [detail.application_record.next_step || "Clarify the operating cadence and comp band."]).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
          </div>
        ) : null}

        {tab === "evidence" ? (
          <div className="split-layout evidence-layout">
            <article className="panel">
              <h2>Source evidence</h2>
              {analysis?.source_evidence?.length ? (
                <div className="list-stack">
                  {analysis.source_evidence.map((item) => (
                    <div key={item.id} className="evidence-item">
                      <div className="toolbar-row tight">
                        <strong>{item.label}</strong>
                        <Badge>{formatPercent(item.confidence)}</Badge>
                      </div>
                      <p>{item.snippet}</p>
                      <small>{item.source_locator || item.kind}</small>
                    </div>
                  ))}
                </div>
              ) : batchRole ? (
                <div className="stack-gap compact">
                  <p>{batchRole.jd_summary || "No JD summary available."}</p>
                  <h3>Required skills</h3>
                  <div className="pill-row">
                    {batchRole.required_skills.map((skill) => (
                      <Badge key={skill}>{skill}</Badge>
                    ))}
                  </div>
                </div>
              ) : (
                <p>No source evidence is available yet.</p>
              )}
            </article>
            <article className="panel">
              <h2>Normalized job</h2>
              {analysis?.posting ? (
                <div className="stack-gap compact">
                  <p>{analysis.posting.jd_summary || "Summary unavailable."}</p>
                  <h3>Responsibilities</h3>
                  <ul>
                    {analysis.posting.responsibilities.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
              ) : batchRole ? (
                <div className="stack-gap compact">
                  <h3>Responsibilities</h3>
                  <ul>
                    {batchRole.responsibilities.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
              ) : (
                <p>Normalized fields will appear here when available.</p>
              )}
            </article>
          </div>
        ) : null}

        {tab === "resume" ? (
          <div className="split-layout">
            <article className="panel">
              <h2>Linked resume</h2>
              {detail.linked_resume ? (
                <div className="stack-gap compact">
                  <p>{detail.linked_resume.display_name}</p>
                  <p className="muted">{detail.linked_resume.canonical_path}</p>
                  <div className="pill-row">
                    <Badge>{titleCase(detail.linked_resume.template_style)}</Badge>
                    <Link href={`/resume/${detail.linked_resume.id}`} className="secondary-link">
                      Open in Resume Studio
                    </Link>
                  </div>
                </div>
              ) : (
                <p>No resume is linked yet. Attach one from your local YAML-backed library.</p>
              )}
              <div className="toolbar-row tight attach-row">
                <select
                  value={selectedResumeId}
                  onChange={(event) => setSelectedResumeId(event.target.value)}
                >
                  <option value="">Select a resume</option>
                  {(resumesQuery.data ?? []).map((resume) => (
                    <option key={resume.id} value={resume.id}>
                      {resume.display_name}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  onClick={() => {
                    if (selectedResumeId) {
                      void attachMutation.mutateAsync(selectedResumeId);
                    }
                  }}
                  disabled={!selectedResumeId || attachMutation.isPending}
                >
                  Attach resume
                </button>
              </div>
            </article>
            <article className="panel">
              <h2>Persona reframing</h2>
              {analysis?.adjacent_personas?.length ? (
                <div className="list-stack">
                  {analysis.adjacent_personas.map((persona) => (
                    <div key={persona.id} className="evidence-item">
                      <div className="toolbar-row tight">
                        <strong>{persona.name}</strong>
                        <Badge tone={persona.fit_delta_vs_primary >= 0 ? "positive" : "warning"}>
                          {persona.fit_delta_vs_primary >= 0 ? "+" : ""}
                          {persona.fit_delta_vs_primary}
                        </Badge>
                      </div>
                      <p>{persona.resume_reframing}</p>
                      <small>{persona.interview_angle}</small>
                    </div>
                  ))}
                </div>
              ) : (
                <p>No adjacent personas have been published for this role.</p>
              )}
            </article>
          </div>
        ) : null}

        {tab === "apply" ? (
          <article className="panel">
            <div className="toolbar-row">
              <div>
                <h2>Application state</h2>
                <p className="muted">Keep the decision record and next step with the opportunity.</p>
              </div>
            </div>
            <form className="stack-gap" onSubmit={onSaveApplication}>
              <div className="form-grid two-col">
                <div>
                  <label htmlFor="application-status">Status</label>
                  <select
                    id="application-status"
                    value={currentApplyDraft.applicationStatus}
                    onChange={(event) =>
                      setApplyDraft((current) => ({
                        notes: current?.notes ?? detail.application_record.notes ?? "",
                        nextStep: current?.nextStep ?? detail.application_record.next_step ?? "",
                        applicationStatus: event.target.value as ApplicationStatus
                      }))
                    }
                  >
                    {[
                      "not_started",
                      "deciding",
                      "tailoring_resume",
                      "ready_to_apply",
                      "applied",
                      "interviewing",
                      "rejected",
                      "archived"
                    ].map((value) => (
                      <option key={value} value={value}>
                        {titleCase(value)}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="next-step">Next step</label>
                  <input
                    id="next-step"
                    value={currentApplyDraft.nextStep}
                    onChange={(event) =>
                      setApplyDraft((current) => ({
                        notes: current?.notes ?? detail.application_record.notes ?? "",
                        nextStep: event.target.value,
                        applicationStatus: current?.applicationStatus ?? detail.application_record.status
                      }))
                    }
                    placeholder="Example: duplicate base resume and emphasize eval harness ownership"
                  />
                </div>
              </div>
              <div>
                <label htmlFor="notes">Decision notes</label>
                <textarea
                  id="notes"
                  value={currentApplyDraft.notes}
                  onChange={(event) =>
                    setApplyDraft((current) => ({
                      notes: event.target.value,
                      nextStep: current?.nextStep ?? detail.application_record.next_step ?? "",
                      applicationStatus: current?.applicationStatus ?? detail.application_record.status
                    }))
                  }
                  rows={6}
                  placeholder="What you learned, what is still unclear, and what to verify next."
                />
              </div>
              <div className="toolbar-row tight">
                <button type="submit" disabled={patchMutation.isPending}>
                  {patchMutation.isPending ? "Saving..." : "Save application state"}
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => void patchMutation.mutateAsync({ archived: true })}
                >
                  Archive opportunity
                </button>
              </div>
            </form>
          </article>
        ) : null}

        {tab === "history" ? (
          <div className="split-layout">
            <article className="panel">
              <h2>Provenance</h2>
              <div className="list-stack">
                {detail.sources.map((source) => (
                  <div key={source.id} className="evidence-item">
                    <div className="toolbar-row tight">
                      <strong>{source.source_label || titleCase(source.origin_type)}</strong>
                      <Badge>{titleCase(source.origin_type)}</Badge>
                    </div>
                    <p className="muted">{source.source_url}</p>
                    <small>{formatDateTime(source.captured_at)}</small>
                  </div>
                ))}
              </div>
            </article>
            <article className="panel">
              <h2>Model history</h2>
              {analysis?.council ? (
                <div className="stack-gap compact">
                  <p>{analysis.council.consensus_summary}</p>
                  <p className="muted">{analysis.council.dissent_summary}</p>
                  <div className="list-stack">
                    {analysis.council.ballots.map((ballot) => (
                      <div key={ballot.id} className="evidence-item">
                        <div className="toolbar-row tight">
                          <strong>{ballot.model_label}</strong>
                          <Badge>{ballot.fit_score != null ? `${Math.round(ballot.fit_score)}/100` : "Pending"}</Badge>
                        </div>
                        <p>{ballot.reasoning_summary || "Reasoning unavailable."}</p>
                      </div>
                    ))}
                  </div>
                </div>
              ) : batchRole ? (
                <div className="stack-gap compact">
                  <p>This opportunity comes from a batch market scan.</p>
                  <p className="muted">Scan: {batchRole.run_label}</p>
                </div>
              ) : (
                <p>No model history is available.</p>
              )}
            </article>
          </div>
        ) : null}
      </section>
    </div>
  );
}
