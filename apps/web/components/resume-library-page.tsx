"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";

import { getResumeLocal, listResumesLocal, saveAsResumeLocal } from "@/lib/resume-api";
import { formatDateTime, titleCase } from "@/lib/format";
import { Badge } from "@/components/ui";
import { Skeleton } from "@/components/skeleton";

export function ResumeLibraryPage() {
  const queryClient = useQueryClient();
  const resumesQuery = useQuery({ queryKey: ["resume-studio-resumes"], queryFn: listResumesLocal });
  const duplicateMutation = useMutation({
    mutationFn: async (payload: { source_resume_id: string; display_name: string }) => {
      const source = await getResumeLocal(payload.source_resume_id);
      return saveAsResumeLocal(payload.source_resume_id, {
        display_name: payload.display_name,
        content: source.content,
        template_style: source.template_style,
        linked_opportunity_id: source.linked_opportunity_id ?? null
      });
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["resume-studio-resumes"] });
    }
  });

  return (
    <div className="page-stack">
      <header className="resume-library-header">
        <p className="eyebrow">Resume Studio</p>
        <h1>Pick a resume</h1>
      </header>
      <section className="panel">
        <div className="toolbar-row">
          <div>
            <h2>Local resumes</h2>
            <p className="muted">Resume Studio reads local YAML files and does not require FastAPI.</p>
          </div>
        </div>
        <div className="list-stack roomy">
          {resumesQuery.isLoading ? (
            <>
              <Skeleton className="skeleton-card tall" />
              <Skeleton className="skeleton-card tall" />
            </>
          ) : resumesQuery.isError ? (
            <div className="setup-callout" role="alert">
              <div>
                <p className="eyebrow">Setup check</p>
                <h3>Resume library is not reachable</h3>
                <p>
                  Resume Studio runs without FastAPI, but the local Next route still needs readable resume paths.
                  Check <code>RESUME_LIBRARY_ROOT</code>, <code>RESUME_DATA_ROOT</code>, and <code>PYTHON_BIN</code>.
                </p>
              </div>
            </div>
          ) : !(resumesQuery.data ?? []).length ? (
            <div className="empty-state">
              <h3>No resumes found</h3>
              <p>
                Add a YAML resume under <code>RESUME_DATA_ROOT</code> or confirm the default{" "}
                <code>.local/resume-library/data</code> directory exists.
              </p>
            </div>
          ) : (
            (resumesQuery.data ?? []).map((resume) => (
              <article key={resume.id} className="list-row">
                <div className="list-row-main">
                  <div className="row-title-block">
                    <Link href={`/resume/${resume.id}`} className="row-title-link">
                      {resume.display_name}
                    </Link>
                    <p className="muted">{resume.canonical_path}</p>
                  </div>
                  <div className="pill-row">
                    <Badge>{titleCase(resume.template_style)}</Badge>
                    {resume.linked_opportunity_id ? <Badge tone="positive">Linked to opportunity</Badge> : null}
                  </div>
                </div>
                <div className="list-row-side">
                  <div className="row-metrics">
                    <div>
                      <span>Last updated</span>
                      <strong>{formatDateTime(resume.updated_at)}</strong>
                    </div>
                    <div>
                      <span>PDF</span>
                      <strong>{resume.latest_pdf_path ? "Generated" : "Not generated"}</strong>
                    </div>
                  </div>
                  <div className="row-actions">
                    <Link href={`/resume/${resume.id}`} className="secondary-link">
                      Open
                    </Link>
                    <button
                      type="button"
                      className="secondary-button"
                      onClick={() => {
                        const nextName = window.prompt("New resume name", `${resume.display_name} Copy`);
                        if (nextName) {
                          void duplicateMutation.mutateAsync({
                            source_resume_id: resume.id,
                            display_name: nextName
                          });
                        }
                      }}
                    >
                      Duplicate from base
                    </button>
                  </div>
                </div>
              </article>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
