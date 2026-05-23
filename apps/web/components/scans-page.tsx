"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import ReactMarkdown from "react-markdown";
import { FormEvent, useMemo, useState } from "react";

import { createRun, executeRun, fetchRunReport, listRunCompanies, listRunRoles, listRuns } from "@/lib/api";
import { formatDateTime, formatPercent, titleCase, verdictTone } from "@/lib/format";
import { Badge, ExternalJobLink, SectionIntro } from "@/components/ui";
import { Skeleton } from "@/components/skeleton";
import { StatusStepper } from "@/components/status-stepper";

const BATCH_STEPS = [
  { key: "stage_1_company_discovery", label: "Discover companies", description: "Cast a wide net and filter for viable targets." },
  { key: "stage_2_role_discovery", label: "Find roles", description: "Collect open roles that could plausibly fit." },
  { key: "stage_3_enrichment", label: "Enrich signals", description: "Add compensation, WLB, team, and news context." },
  { key: "stage_4_scoring", label: "Score fit", description: "Apply dealbreakers and weighted rubric scoring." },
  { key: "stage_5_ranking", label: "Rank options", description: "Group opportunities into action tiers." },
  { key: "stage_6_report", label: "Write report", description: "Prepare the final shortlist report." }
] as const;

export function ScansPage() {
  const queryClient = useQueryClient();
  const [runLabel, setRunLabel] = useState("Market scan");
  const [manualSelectedRunId, setManualSelectedRunId] = useState<string | null>(null);
  const runsQuery = useQuery({ queryKey: ["runs"], queryFn: listRuns, refetchInterval: 8000 });
  const selectedRunId = manualSelectedRunId ?? runsQuery.data?.[0]?.id ?? null;
  const companiesQuery = useQuery({
    queryKey: ["run-companies", selectedRunId],
    queryFn: () => listRunCompanies(selectedRunId as string),
    enabled: Boolean(selectedRunId)
  });
  const rolesQuery = useQuery({
    queryKey: ["run-roles", selectedRunId],
    queryFn: () => listRunRoles(selectedRunId as string),
    enabled: Boolean(selectedRunId)
  });
  const reportQuery = useQuery({
    queryKey: ["run-report", selectedRunId, runsQuery.data?.find((item) => item.id === selectedRunId)?.status],
    queryFn: () => fetchRunReport(selectedRunId as string),
    enabled: Boolean(selectedRunId && runsQuery.data?.find((item) => item.id === selectedRunId)?.status === "completed")
  });

  const createMutation = useMutation({
    mutationFn: () => createRun(runLabel),
    onSuccess: async (run) => {
      setManualSelectedRunId(run.id);
      await queryClient.invalidateQueries({ queryKey: ["runs"] });
    }
  });

  const rerunMutation = useMutation({
    mutationFn: () => executeRun(selectedRunId as string),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["runs"] });
      await queryClient.invalidateQueries({ queryKey: ["run-roles", selectedRunId] });
      await queryClient.invalidateQueries({ queryKey: ["run-companies", selectedRunId] });
    }
  });

  const selectedRun = useMemo(
    () => runsQuery.data?.find((item) => item.id === selectedRunId) ?? null,
    [runsQuery.data, selectedRunId]
  );
  const topRoles = useMemo(
    () =>
      [...(rolesQuery.data ?? [])]
        .sort((left, right) => (right.score?.weighted_score ?? 0) - (left.score?.weighted_score ?? 0))
        .slice(0, 8),
    [rolesQuery.data]
  );

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await createMutation.mutateAsync();
  }

  return (
    <div className="page-stack">
      <SectionIntro
        eyebrow="Market Scans"
        title="Run broad scans"
        copy="Use this for breadth. Review only the ranked roles that look worth saving."
      />

      <section className="hero-panel">
        <form className="inline-form" onSubmit={onSubmit}>
          <div>
            <label htmlFor="run-label">Scan label</label>
            <input id="run-label" value={runLabel} onChange={(event) => setRunLabel(event.target.value)} />
          </div>
          <button type="submit" disabled={createMutation.isPending}>
            {createMutation.isPending ? "Starting..." : "Start market scan"}
          </button>
        </form>
      </section>

      <section className="split-layout scans-layout">
        <article className="panel">
          <div className="toolbar-row tight">
            <div>
              <p className="eyebrow">Recent scans</p>
              <h2>Recent scans</h2>
            </div>
          </div>
          <div className="list-stack">
            {runsQuery.isLoading ? (
              <>
                <Skeleton className="skeleton-card" />
                <Skeleton className="skeleton-card" />
              </>
            ) : (
              (runsQuery.data ?? []).map((run) => (
                <button
                  key={run.id}
                  type="button"
                  className={`selection-card ${selectedRunId === run.id ? "active" : ""}`}
                  onClick={() => setManualSelectedRunId(run.id)}
                >
                  <div className="selection-meta">
                    <strong>{run.label}</strong>
                    <Badge tone={verdictTone(run.status)}>{titleCase(run.status)}</Badge>
                  </div>
                  <p className="muted">{formatDateTime(run.updated_at)}</p>
                </button>
              ))
            )}
          </div>
        </article>

        <article className="panel">
          {selectedRun ? (
            <div className="stack-gap">
              <div className="toolbar-row">
                <div>
                  <p className="eyebrow">Scan status</p>
                  <h2>{selectedRun.label}</h2>
                  <p className="muted">{selectedRun.notes || "This run progressively discovers and ranks roles."}</p>
                </div>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => void rerunMutation.mutateAsync()}
                  disabled={rerunMutation.isPending}
                >
                  Re-run selected scan
                </button>
              </div>
              <StatusStepper
                steps={BATCH_STEPS as unknown as { key: string; label: string; description: string }[]}
                currentStep={selectedRun.current_stage}
                progressPercent={selectedRun.progress_percent}
                status={selectedRun.status}
              />
              <div className="summary-grid compact-grid">
                <article className="summary-card">
                  <span>Companies</span>
                  <strong>{companiesQuery.data?.length ?? 0}</strong>
                </article>
                <article className="summary-card">
                  <span>Roles</span>
                  <strong>{rolesQuery.data?.length ?? 0}</strong>
                </article>
                <article className="summary-card">
                  <span>Progress</span>
                  <strong>{formatPercent(selectedRun.progress_percent / 100)}</strong>
                </article>
              </div>
              <div className="list-stack">
                {rolesQuery.isLoading ? (
                  <>
                    <Skeleton className="skeleton-card tall" />
                    <Skeleton className="skeleton-card tall" />
                  </>
                ) : topRoles.length ? (
                  topRoles.map((role) => (
                    <article key={role.id} className="list-row">
                      <div className="list-row-main">
                        <div className="row-title-block">
                          <p className="eyebrow">{companiesQuery.data?.find((company) => company.id === role.company_id)?.name || "Company"}</p>
                          <strong>{role.title}</strong>
                          <p className="muted">{role.jd_summary || "Summary unavailable."}</p>
                        </div>
                        <div className="pill-row">
                          <Badge tone={verdictTone(role.verdict)}>{titleCase(role.verdict)}</Badge>
                          <Badge>{role.score?.weighted_score?.toFixed(1) ?? "-"}</Badge>
                        </div>
                      </div>
                      <div className="row-actions">
                        <ExternalJobLink href={role.source_url} />
                        <Link href="/library" className="secondary-link">
                          Review in library
                        </Link>
                      </div>
                    </article>
                  ))
                ) : (
                  <p>No roles ranked yet.</p>
                )}
              </div>
              <details className="report-card">
                <summary>Generated report</summary>
                {reportQuery.data ? <ReactMarkdown>{reportQuery.data}</ReactMarkdown> : <p>Report appears when the scan completes.</p>}
              </details>
            </div>
          ) : (
            <div className="empty-state">
              <h3>No scan selected</h3>
              <p>Create or select a market scan to review its ranked roles and report.</p>
            </div>
          )}
        </article>
      </section>
    </div>
  );
}
