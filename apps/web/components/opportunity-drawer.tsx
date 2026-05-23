"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useState } from "react";

import { attachResume, getOpportunity, listResumes, patchOpportunity } from "@/lib/api";
import {
  compactText,
  confidenceLabel,
  formatDate,
  formatDateTime,
  queueStageLabel,
  titleCase,
  verdictTone
} from "@/lib/format";
import type { ApplicationStatus, OpportunityWorkflowStatus, QueueStage } from "@/lib/types";
import { Badge, ExternalJobLink } from "@/components/ui";
import { Skeleton } from "@/components/skeleton";

function stageTone(value: QueueStage | undefined) {
  if (value === "ready" || value === "applied" || value === "interviewing") return "positive";
  if (value === "tailor" || value === "review") return "warning";
  if (value === "closed") return "negative";
  return "neutral";
}

function validationTone(value: string | undefined) {
  if (value === "validated") return "positive";
  if (value === "pending") return "warning";
  return "negative";
}

function mapStageToPatch(stage: QueueStage): {
  workflow_status: OpportunityWorkflowStatus;
  application_status: ApplicationStatus;
  archived?: boolean;
} {
  if (stage === "tailor") {
    return {
      workflow_status: "resume_in_progress",
      application_status: "tailoring_resume"
    };
  }
  if (stage === "ready") {
    return {
      workflow_status: "ready_to_apply",
      application_status: "ready_to_apply"
    };
  }
  if (stage === "applied") {
    return {
      workflow_status: "applied",
      application_status: "applied"
    };
  }
  if (stage === "interviewing") {
    return {
      workflow_status: "applied",
      application_status: "interviewing"
    };
  }
  if (stage === "closed") {
    return {
      workflow_status: "archived",
      application_status: "archived",
      archived: true
    };
  }
  return {
    workflow_status: "reviewing",
    application_status: "deciding"
  };
}

export function OpportunityDrawer({
  opportunityId,
  open,
  onClose
}: {
  opportunityId: string | null;
  open: boolean;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [trackerDraft, setTrackerDraft] = useState<{
    stage: QueueStage;
    nextStep: string;
    notes: string;
  } | null>(null);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose, open]);

  const detailQuery = useQuery({
    queryKey: ["opportunity", opportunityId],
    queryFn: () => getOpportunity(opportunityId as string),
    enabled: open && Boolean(opportunityId),
    refetchInterval: (query) => {
      const status = query.state.data?.link_analysis?.status;
      return status === "pending" || status === "running" ? 2500 : false;
    }
  });
  const resumesQuery = useQuery({
    queryKey: ["resumes"],
    queryFn: listResumes,
    enabled: open
  });

  const patchMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) => patchOpportunity(opportunityId as string, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["opportunity", opportunityId] });
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
      setTrackerDraft(null);
    }
  });
  const attachMutation = useMutation({
    mutationFn: (resumeId: string) => attachResume(opportunityId as string, resumeId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["opportunity", opportunityId] });
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
      await queryClient.invalidateQueries({ queryKey: ["resumes"] });
      setSelectedResumeId("");
    }
  });

  if (!open || !opportunityId) return null;

  const detail = detailQuery.data;
  const opportunity = detail?.opportunity;
  const currentStage = (trackerDraft?.stage ?? opportunity?.queue_stage ?? "review") as QueueStage;
  const currentNextStep = trackerDraft?.nextStep ?? detail?.application_record.next_step ?? "";
  const currentNotes = trackerDraft?.notes ?? detail?.application_record.notes ?? "";
  const reviewStatus = detail?.link_analysis?.status;
  const reviewPending = reviewStatus === "pending" || reviewStatus === "running";
  const sourceLabel = opportunity?.source_vendor === "manual" ? "Pasted JD" : "Link import";
  const topEvidence = detail?.link_analysis?.source_evidence?.[0];
  const modelDissent =
    detail?.link_analysis?.council?.dissent_summary ||
    (opportunity?.disagreement_level ? `${titleCase(opportunity.disagreement_level)} disagreement recorded.` : null);

  async function saveTracker() {
    const mapped = mapStageToPatch(currentStage);
    await patchMutation.mutateAsync({
      ...mapped,
      next_step: currentNextStep,
      notes: currentNotes
    });
  }

  async function quickSet(stage: QueueStage) {
    const mapped = mapStageToPatch(stage);
    await patchMutation.mutateAsync(mapped);
  }

  return (
    <div className="drawer-shell" role="dialog" aria-modal="true" aria-label="Opportunity details">
      <button type="button" className="drawer-backdrop" onClick={onClose} aria-label="Close details" />
      <aside className="drawer-panel">
        {detailQuery.isLoading || !detail || !opportunity ? (
          <div className="stack-gap">
            <Skeleton className="skeleton-line large" />
            <Skeleton className="skeleton-panel" />
            <Skeleton className="skeleton-card tall" />
          </div>
        ) : (
          <>
            <div className="drawer-header">
              <div className="stack-gap compact">
                <p className="eyebrow">{opportunity.company_name}</p>
                <h2>{opportunity.title}</h2>
                <p className="muted">
                  {[opportunity.location || "Location pending", opportunity.work_mode ? titleCase(opportunity.work_mode) : null]
                    .filter(Boolean)
                    .join(" • ")}
                </p>
              </div>
              <button type="button" className="secondary-button drawer-close" onClick={onClose}>
                Close
              </button>
            </div>

            <div className="pill-row">
              <Badge>{sourceLabel}</Badge>
              <Badge tone={stageTone(opportunity.queue_stage)}>{queueStageLabel(opportunity.queue_stage)}</Badge>
              {opportunity.fit_verdict ? (
                <Badge tone={verdictTone(opportunity.fit_verdict)}>{compactText(opportunity.fit_verdict)}</Badge>
              ) : null}
              {opportunity.source_vendor !== "manual" ? (
                <Badge tone={validationTone(opportunity.source_validation_status)}>
                  {titleCase(opportunity.source_validation_status)}
                </Badge>
              ) : null}
              <Badge>{confidenceLabel(opportunity.confidence)}</Badge>
            </div>

            <section className="drawer-section decision-receipt">
              <div className="drawer-section-head">
                <div>
                  <p className="eyebrow">Recommendation record</p>
                  <h3>Decision receipt</h3>
                  <p className="muted">
                    The minimum record for trusting this recommendation: action, confidence, evidence, risk, and dissent.
                  </p>
                </div>
              </div>
              <div className="receipt-grid">
                <div className="receipt-item">
                  <span>Recommended action</span>
                  <strong>{compactText(opportunity.recommended_action) || "Needs review"}</strong>
                </div>
                <div className="receipt-item">
                  <span>Confidence</span>
                  <strong>{confidenceLabel(opportunity.confidence)}</strong>
                </div>
                <div className="receipt-item">
                  <span>Top evidence</span>
                  <strong>{topEvidence?.label || "Evidence pending"}</strong>
                  <p>{topEvidence?.snippet || "No extracted source evidence has been published yet."}</p>
                </div>
                <div className="receipt-item">
                  <span>Primary risk</span>
                  <strong>{detail.link_analysis?.blocking_risks?.[0] || "No hard blocker recorded"}</strong>
                  <p>{opportunity.why_not_summary || "Verify compensation, scope, and operating cadence before applying."}</p>
                </div>
                <div className="receipt-item wide">
                  <span>Model dissent</span>
                  <strong>{modelDissent ? "Inspect dissent" : "No dissent published"}</strong>
                  <p>{modelDissent || "Single-model or batch review did not publish a dissent summary."}</p>
                </div>
              </div>
            </section>

            <section className="drawer-section">
              <div className="drawer-section-head">
                <div>
                  <h3>Decision</h3>
                  <p className="muted">
                    {opportunity.source_vendor === "manual"
                      ? "Reviewed from pasted description."
                      : "Reviewed from the provided job link."}
                  </p>
                  <p className="muted">
                    {reviewPending
                      ? detail.link_analysis?.stage_notes || "Review in progress."
                      : opportunity.why_fit_summary || "Decision summary pending."}
                  </p>
                </div>
                {opportunity.resolved_source_url ? (
                  <ExternalJobLink href={opportunity.resolved_source_url} />
                ) : null}
              </div>
              <div className="drawer-actions">
                <button type="button" onClick={() => void quickSet("tailor")} disabled={patchMutation.isPending}>
                  Tailor resume
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => void quickSet("ready")}
                  disabled={patchMutation.isPending}
                >
                  Ready to apply
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => void quickSet("applied")}
                  disabled={patchMutation.isPending}
                >
                  Mark applied
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => void quickSet("closed")}
                  disabled={patchMutation.isPending}
                >
                  Close role
                </button>
              </div>
            </section>

            <section className="drawer-section">
              <h3>Risks</h3>
              <p className="muted">{opportunity.why_not_summary || "No major blockers recorded yet."}</p>
              <ul>
                {(detail.link_analysis?.blocking_risks?.length
                  ? detail.link_analysis.blocking_risks
                  : ["Verify compensation, meeting cadence, and role ownership before applying."]).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>

            <section className="drawer-section">
              <div className="drawer-section-head">
                <div>
                  <h3>Resume</h3>
                  <p className="muted">
                    {detail.linked_resume ? detail.linked_resume.display_name : "No resume linked yet."}
                  </p>
                </div>
                {detail.linked_resume ? (
                  <Link href={`/resume/${detail.linked_resume.id}`} className="secondary-link">
                    Open in Resume Studio
                  </Link>
                ) : null}
              </div>
              {detail.linked_resume ? <p className="muted">{detail.linked_resume.canonical_path}</p> : null}
              <div className="drawer-inline-form">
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
                  onClick={() => selectedResumeId && void attachMutation.mutateAsync(selectedResumeId)}
                  disabled={!selectedResumeId || attachMutation.isPending}
                >
                  Link resume
                </button>
              </div>
            </section>

            <section className="drawer-section">
              <h3>Tracker</h3>
              <div className="form-grid two-col">
                <div>
                  <label htmlFor="queue-stage">Stage</label>
                  <select
                    id="queue-stage"
                    value={currentStage}
                    onChange={(event) =>
                      setTrackerDraft((current) => ({
                        stage: event.target.value as QueueStage,
                        nextStep: current?.nextStep ?? detail.application_record.next_step ?? "",
                        notes: current?.notes ?? detail.application_record.notes ?? ""
                      }))
                    }
                  >
                    {["review", "tailor", "ready", "applied", "interviewing", "closed"].map((value) => (
                      <option key={value} value={value}>
                        {queueStageLabel(value)}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="applied-date">Applied on</label>
                  <input id="applied-date" value={formatDate(detail.application_record.applied_at)} readOnly />
                </div>
              </div>
              <div>
                <label htmlFor="next-step">Next step</label>
                <input
                  id="next-step"
                  value={currentNextStep}
                  onChange={(event) =>
                    setTrackerDraft((current) => ({
                      stage: current?.stage ?? (opportunity.queue_stage || "review"),
                      nextStep: event.target.value,
                      notes: current?.notes ?? detail.application_record.notes ?? ""
                    }))
                  }
                  placeholder="What should happen next?"
                />
              </div>
              <div>
                <label htmlFor="decision-notes">Notes</label>
                <textarea
                  id="decision-notes"
                  rows={5}
                  value={currentNotes}
                  onChange={(event) =>
                    setTrackerDraft((current) => ({
                      stage: current?.stage ?? (opportunity.queue_stage || "review"),
                      nextStep: current?.nextStep ?? detail.application_record.next_step ?? "",
                      notes: event.target.value
                    }))
                  }
                  placeholder="Keep short notes here."
                />
              </div>
              <div className="drawer-actions">
                <button type="button" onClick={() => void saveTracker()} disabled={patchMutation.isPending}>
                  {patchMutation.isPending ? "Saving..." : "Save tracker"}
                </button>
                <span className="muted">Updated {formatDateTime(opportunity.updated_at)}</span>
              </div>
            </section>

            <details className="drawer-section drawer-details">
              <summary>Details</summary>
              <div className="stack-gap compact">
                <div>
                  <h4>Evidence</h4>
                  {detail.link_analysis?.source_evidence?.length ? (
                    <div className="list-stack">
                      {detail.link_analysis.source_evidence.map((item) => (
                        <div key={item.id} className="evidence-item">
                          <div className="toolbar-row tight">
                            <strong>{item.label}</strong>
                            <Badge>{Math.round(item.confidence * 100)}%</Badge>
                          </div>
                          <p>{item.snippet}</p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="muted">No extracted evidence yet.</p>
                  )}
                </div>
                <div>
                  <h4>Provenance</h4>
                  <div className="list-stack">
                    {detail.sources.map((source) => (
                      <div key={source.id} className="evidence-item">
                        <strong>{source.source_label || titleCase(source.origin_type)}</strong>
                        <p className="muted">{source.source_url}</p>
                        <small>{formatDateTime(source.captured_at)}</small>
                      </div>
                    ))}
                  </div>
                </div>
                <div>
                  <h4>Normalized job</h4>
                  <p>{detail.link_analysis?.posting?.jd_summary || detail.batch_role?.jd_summary || "Summary unavailable."}</p>
                </div>
                {detail.link_analysis?.council ? (
                  <div>
                    <h4>Advanced review</h4>
                    <p>{detail.link_analysis.council.consensus_summary || "Council review summary unavailable."}</p>
                  </div>
                ) : null}
              </div>
            </details>
          </>
        )}
      </aside>
    </div>
  );
}
