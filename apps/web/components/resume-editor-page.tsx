"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ChangeEvent, useEffect, useMemo, useState } from "react";
import YAML from "yaml";

import {
  generateResumeLocal,
  getResumeLocal,
  listResumesLocal,
  resumePdfUrlLocal,
  saveAsResumeLocal,
  updateResumeLocal
} from "@/lib/resume-api";
import {
  ResumeBullet,
  ResumeCertificationEntry,
  ResumeContent,
  ResumeDocument,
  ResumeEducationEntry,
  ResumeExperienceEntry,
  ResumeProjectEntry
} from "@/lib/types";
import { titleCase } from "@/lib/format";
import { Badge } from "@/components/ui";
import { Skeleton } from "@/components/skeleton";

type ResumeTab =
  | "identity"
  | "summary"
  | "skills"
  | "experience"
  | "education"
  | "earlier"
  | "projects";

type ResumeViewportMode = "editor" | "preview";

const SECTION_OPTIONS = ["summary", "skills", "education", "experience", "earlier_experience", "projects"];
const SECTION_LABELS: Record<string, string> = {
  summary: "Professional Summary",
  skills: "Skills",
  education: "Education & Coursework",
  experience: "Work Experience",
  earlier_experience: "Earlier Experience",
  projects: "Projects"
};

function emptyBullet(): ResumeBullet {
  return { heading: "", text: "", tags: [] };
}

function emptyExperience(): ResumeExperienceEntry {
  return {
    title: "",
    company: "",
    location: "",
    start_date: "",
    end_date: "",
    description: "",
    bullets: [emptyBullet()]
  };
}

function emptyEducation(): ResumeEducationEntry {
  return { credential: "", school: "", location: "", end_date: "" };
}

function emptyCertification(): ResumeCertificationEntry {
  return { program: "", organization: "", year: "" };
}

function emptyProject(): ResumeProjectEntry {
  return { name: "", meta: "", link: "", description: "", bullets: [] };
}

function normalizeResumeContent(content: ResumeDocument["content"] | undefined): ResumeContent {
  return {
    personal: {
      name: content?.personal?.name ?? "",
      titles: content?.personal?.titles ?? [],
      phone: content?.personal?.phone ?? "",
      email: content?.personal?.email ?? "",
      location: content?.personal?.location ?? "",
      linkedin: content?.personal?.linkedin ?? "",
      github: content?.personal?.github ?? "",
      website: content?.personal?.website ?? ""
    },
    summary: content?.summary ?? "",
    expertise: {
      professional_label: content?.expertise?.professional_label ?? "Professional",
      technical_label: content?.expertise?.technical_label ?? "Technical",
      professional_skills: content?.expertise?.professional_skills ?? [],
      technical_skills: content?.expertise?.technical_skills ?? []
    },
    experience: content?.experience ?? [],
    education: content?.education ?? [],
    certifications: content?.certifications ?? [],
    earlier_experience: content?.earlier_experience ?? [],
    projects: content?.projects ?? [],
    hidden_sections: content?.hidden_sections ?? [],
    section_order: content?.section_order ?? SECTION_OPTIONS
  };
}

function commaList(value: string): string[] {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

export function ResumeEditorPage({ resumeId }: { resumeId: string }) {
  const router = useRouter();
  const pathname = usePathname();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<ResumeTab>("identity");
  const [viewportMode, setViewportMode] = useState<ResumeViewportMode>("editor");
  const [draftState, setDraftState] = useState<ResumeContent | null>(null);
  const [templateStyleState, setTemplateStyleState] = useState<string | null>(null);
  const [saveAsName, setSaveAsName] = useState("");
  const [loadResumeId, setLoadResumeId] = useState(resumeId);
  const [texSource, setTexSource] = useState("");
  const [logExcerpt, setLogExcerpt] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const resumeQuery = useQuery({
    queryKey: ["resume-studio-resume", resumeId],
    queryFn: () => getResumeLocal(resumeId)
  });

  const resumeListQuery = useQuery({
    queryKey: ["resume-studio-resumes"],
    queryFn: listResumesLocal
  });

  const draft = useMemo(
    () => draftState ?? normalizeResumeContent(resumeQuery.data?.content),
    [draftState, resumeQuery.data?.content]
  );
  const displayName = resumeQuery.data?.display_name ?? "Resume";
  const templateStyle = templateStyleState ?? resumeQuery.data?.template_style ?? "professional";

  const saveMutation = useMutation({
    mutationFn: () =>
      updateResumeLocal(resumeId, {
        display_name: displayName,
        template_style: templateStyle,
        linked_opportunity_id: resumeQuery.data?.linked_opportunity_id ?? null,
        content: draft
      }),
    onSuccess: async () => {
      setDraftState(null);
      setTemplateStyleState(null);
      setErrorMessage(null);
      await queryClient.invalidateQueries({ queryKey: ["resume-studio-resume", resumeId] });
      await queryClient.invalidateQueries({ queryKey: ["resume-studio-resumes"] });
    }
  });

  const generateMutation = useMutation({
    mutationFn: async () => {
      await saveMutation.mutateAsync();
      return generateResumeLocal(resumeId);
    },
    onSuccess: async (result) => {
      setTexSource(result.tex_source);
      setLogExcerpt(result.log_excerpt);
      setErrorMessage(null);
      await queryClient.invalidateQueries({ queryKey: ["resume-studio-resume", resumeId] });
      await queryClient.invalidateQueries({ queryKey: ["resume-studio-resumes"] });
    }
  });

  const saveAsMutation = useMutation({
    mutationFn: async () => {
      const nextName = (saveAsName || `${displayName} Copy`).trim();
      if (!nextName) {
        throw new Error("Enter a file name for Save As.");
      }
      return saveAsResumeLocal(resumeId, {
        display_name: nextName,
        content: draft,
        template_style: templateStyle,
        linked_opportunity_id: resumeQuery.data?.linked_opportunity_id ?? null
      });
    },
    onSuccess: async (created) => {
      setSaveAsName("");
      setDraftState(null);
      setTemplateStyleState(null);
      setErrorMessage(null);
      await queryClient.invalidateQueries({ queryKey: ["resume-studio-resumes"] });
      router.push(`/resume/${created.id}`);
    }
  });

  const previewUrl = useMemo(() => {
    if (!resumeQuery.data?.latest_pdf_path) return null;
    return resumePdfUrlLocal(resumeId);
  }, [resumeId, resumeQuery.data?.latest_pdf_path]);

  const isDirty = draftState !== null || templateStyleState !== null;

  useEffect(() => {
    setLoadResumeId(resumeId);
  }, [resumeId]);

  useEffect(() => {
    if (!isDirty) return;
    const onBeforeUnload = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, [isDirty]);

  useEffect(() => {
    if (!isDirty) return;
    const onDocumentClick = (event: MouseEvent) => {
      const target = event.target as HTMLElement | null;
      const anchor = target?.closest("a[href]") as HTMLAnchorElement | null;
      if (!anchor) return;
      if (anchor.hasAttribute("download")) return;
      if (anchor.target && anchor.target !== "_self") return;
      const href = anchor.getAttribute("href");
      if (!href || href.startsWith("#") || href.startsWith("mailto:") || href.startsWith("tel:")) return;
      const next = new URL(anchor.href, window.location.href);
      if (next.origin !== window.location.origin) return;
      if (next.pathname === pathname) return;
      if (!window.confirm("You have unsaved changes. Discard and continue?")) {
        event.preventDefault();
        event.stopPropagation();
      }
    };
    document.addEventListener("click", onDocumentClick, true);
    return () => document.removeEventListener("click", onDocumentClick, true);
  }, [isDirty, pathname]);

  function updateExperienceList(
    key: "experience" | "earlier_experience",
    next: ResumeExperienceEntry[]
  ) {
    setDraftState((current) => ({ ...(current ?? draft), [key]: next }));
  }

  function updateEducation(next: ResumeEducationEntry[]) {
    setDraftState((current) => ({ ...(current ?? draft), education: next }));
  }

  function updateCertifications(next: ResumeCertificationEntry[]) {
    setDraftState((current) => ({ ...(current ?? draft), certifications: next }));
  }

  function updateProjects(next: ResumeProjectEntry[]) {
    setDraftState((current) => ({ ...(current ?? draft), projects: next }));
  }

  async function onUploadYaml(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const parsed = YAML.parse(text) as ResumeContent;
      setDraftState(normalizeResumeContent(parsed));
      setErrorMessage(null);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Invalid YAML file.");
    }
  }

  async function onSave() {
    try {
      await saveMutation.mutateAsync();
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Failed to save resume.");
    }
  }

  async function onGenerate() {
    try {
      await generateMutation.mutateAsync();
      setViewportMode("preview");
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Failed to generate PDF.");
    }
  }

  async function onSaveAs() {
    try {
      await saveAsMutation.mutateAsync();
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Save As failed.");
    }
  }

  function onLoadSelectedResume() {
    if (!loadResumeId || loadResumeId === resumeId) return;
    if (isDirty && !window.confirm("You have unsaved changes. Discard and load another resume?")) {
      return;
    }
    router.push(`/resume/${loadResumeId}`);
  }

  function updateSectionOrder(nextOrder: string[]) {
    setDraftState((current) => ({ ...(current ?? draft), section_order: nextOrder }));
  }

  function updateHiddenSections(nextHidden: string[]) {
    setDraftState((current) => ({ ...(current ?? draft), hidden_sections: nextHidden }));
  }

  if (resumeQuery.isLoading || !draft) {
    return (
      <div className="page-stack">
        <Skeleton className="skeleton-line large" />
        <Skeleton className="skeleton-panel" />
        <Skeleton className="skeleton-panel" />
      </div>
    );
  }

  const tabs: Array<{ key: ResumeTab; label: string }> = [
    { key: "identity", label: "Identity" },
    { key: "summary", label: "Summary" },
    { key: "skills", label: "Skills" },
    { key: "experience", label: "Experience" },
    { key: "education", label: "Education" },
    { key: "earlier", label: "Earlier" },
    { key: "projects", label: "Projects" }
  ];

  return (
    <div className="page-stack resume-page">
      <header className="resume-editor-header">
        <div>
          <p className="eyebrow">Resume Studio</p>
          <h1>{displayName}</h1>
        </div>
        <div className="pill-row">
          <Badge>{titleCase(templateStyle)}</Badge>
          {isDirty ? <Badge tone="warning">Unsaved</Badge> : <Badge tone="positive">Saved</Badge>}
          {resumeQuery.data?.linked_opportunity_id ? (
            <Link href={`/opportunities/${resumeQuery.data.linked_opportunity_id}`} className="secondary-link">
              Linked opportunity
            </Link>
          ) : null}
        </div>
      </header>

      <div className="resume-viewport-toggle" role="tablist" aria-label="Resume viewport mode">
        <button
          type="button"
          className={`tab-button ${viewportMode === "editor" ? "active" : ""}`}
          onClick={() => setViewportMode("editor")}
        >
          Editor
        </button>
        <button
          type="button"
          className={`tab-button ${viewportMode === "preview" ? "active" : ""}`}
          onClick={() => setViewportMode("preview")}
        >
          Preview
        </button>
      </div>

      <section className="resume-focus-layout">
        <div className={`panel resume-editor-pane ${viewportMode === "preview" ? "mobile-hidden" : ""}`}>
          <section className="resume-control-strip">
            <div className="resume-control-grid">
              <div>
                <label htmlFor="template-style">Template</label>
                <select
                  id="template-style"
                  value={templateStyle}
                  onChange={(event) => setTemplateStyleState(event.target.value)}
                >
                  <option value="professional">Professional</option>
                  <option value="classic">Classic</option>
                  <option value="jake_new">Jake New</option>
                </select>
              </div>
              <div>
                <label htmlFor="load-resume">Load</label>
                <select
                  id="load-resume"
                  value={loadResumeId}
                  onChange={(event) => setLoadResumeId(event.target.value)}
                >
                  {(resumeListQuery.data ?? []).map((resume) => (
                    <option key={resume.id} value={resume.id}>
                      {resume.display_name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="save-as-name">Save As</label>
                <input
                  id="save-as-name"
                  placeholder="resume_samsara"
                  value={saveAsName}
                  onChange={(event) => setSaveAsName(event.target.value)}
                />
              </div>
            </div>
            <div className="button-row resume-primary-actions">
              <button type="button" className="secondary-button" onClick={onLoadSelectedResume}>
                Load
              </button>
              <button type="button" onClick={() => void onSave()} disabled={saveMutation.isPending}>
                {saveMutation.isPending ? "Saving..." : "Save"}
              </button>
              <button type="button" onClick={() => void onSaveAs()} disabled={saveAsMutation.isPending}>
                {saveAsMutation.isPending ? "Saving copy..." : "Save As"}
              </button>
              <button type="button" onClick={() => void onGenerate()} disabled={generateMutation.isPending}>
                {generateMutation.isPending ? "Generating..." : "Generate"}
              </button>
            </div>

            <details className="resume-disclosure">
              <summary>Edit sections</summary>
              <SectionManager
                sectionOrder={draft.section_order}
                hiddenSections={draft.hidden_sections}
                onOrderChange={updateSectionOrder}
                onHiddenChange={updateHiddenSections}
              />
            </details>

            <details className="resume-disclosure">
              <summary>File tools</summary>
              <div className="button-row">
                <button type="button" className="secondary-button" onClick={() => void resumeQuery.refetch()}>
                  Reload from disk
                </button>
                <label className="upload-control">
                  <span>Upload YAML</span>
                  <input type="file" accept=".yaml,.yml" onChange={onUploadYaml} />
                </label>
              </div>
            </details>

            <details className="resume-disclosure">
              <summary>Debug</summary>
              <div className="stack-gap compact">
                <details>
                  <summary>YAML</summary>
                  <pre className="code-block">{YAML.stringify(draft)}</pre>
                </details>
                {texSource ? (
                  <details>
                    <summary>LaTeX</summary>
                    <pre className="code-block">{texSource}</pre>
                  </details>
                ) : null}
                {logExcerpt ? (
                  <details>
                    <summary>Build log</summary>
                    <pre className="code-block">{logExcerpt}</pre>
                  </details>
                ) : null}
              </div>
            </details>

            {errorMessage ? <p className="error-message">{errorMessage}</p> : null}
          </section>

          <section className="resume-editor-content">
            <div className="tab-row" role="tablist" aria-label="Resume sections">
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

            {tab === "identity" ? (
              <div className="stack-gap">
                <div className="form-grid two-col">
                  <div>
                    <label htmlFor="resume-name">Name</label>
                    <input id="resume-name" value={draft.personal.name} onChange={(event) => setDraftState((current) => current ? { ...current, personal: { ...current.personal, name: event.target.value } } : current)} />
                  </div>
                  <div>
                    <label htmlFor="resume-location">Location</label>
                    <input id="resume-location" value={draft.personal.location} onChange={(event) => setDraftState((current) => current ? { ...current, personal: { ...current.personal, location: event.target.value } } : current)} />
                  </div>
                </div>
                <div className="form-grid three-col">
                  <div>
                    <label htmlFor="resume-phone">Phone</label>
                    <input id="resume-phone" value={draft.personal.phone} onChange={(event) => setDraftState((current) => current ? { ...current, personal: { ...current.personal, phone: event.target.value } } : current)} />
                  </div>
                  <div>
                    <label htmlFor="resume-email">Email</label>
                    <input id="resume-email" value={draft.personal.email} onChange={(event) => setDraftState((current) => current ? { ...current, personal: { ...current.personal, email: event.target.value } } : current)} />
                  </div>
                  <div>
                    <label htmlFor="resume-titles">Titles</label>
                    <input id="resume-titles" value={draft.personal.titles.join(", ")} onChange={(event) => setDraftState((current) => current ? { ...current, personal: { ...current.personal, titles: commaList(event.target.value) } } : current)} />
                  </div>
                </div>
                <div className="form-grid two-col">
                  <div>
                    <label htmlFor="resume-linkedin">LinkedIn</label>
                    <input id="resume-linkedin" value={draft.personal.linkedin} onChange={(event) => setDraftState((current) => current ? { ...current, personal: { ...current.personal, linkedin: event.target.value } } : current)} />
                  </div>
                  <div>
                    <label htmlFor="resume-github">GitHub / Website</label>
                    <input id="resume-github" value={draft.personal.github ?? ""} onChange={(event) => setDraftState((current) => current ? { ...current, personal: { ...current.personal, github: event.target.value } } : current)} />
                  </div>
                </div>
              </div>
            ) : null}

            {tab === "summary" ? (
              <div className="stack-gap">
                <div>
                  <label htmlFor="resume-summary">Professional summary</label>
                  <textarea id="resume-summary" rows={8} value={draft.summary} onChange={(event) => setDraftState((current) => current ? { ...current, summary: event.target.value } : current)} />
                </div>
              </div>
            ) : null}

            {tab === "skills" ? (
              <div className="stack-gap">
                <div className="form-grid two-col">
                  <div>
                    <label htmlFor="professional-label">First skill group label</label>
                    <input id="professional-label" value={draft.expertise.professional_label || ""} onChange={(event) => setDraftState((current) => current ? { ...current, expertise: { ...current.expertise, professional_label: event.target.value } } : current)} />
                  </div>
                  <div>
                    <label htmlFor="technical-label">Second skill group label</label>
                    <input id="technical-label" value={draft.expertise.technical_label || ""} onChange={(event) => setDraftState((current) => current ? { ...current, expertise: { ...current.expertise, technical_label: event.target.value } } : current)} />
                  </div>
                </div>
                <div>
                  <label htmlFor="professional-skills">First group</label>
                  <textarea id="professional-skills" rows={5} value={draft.expertise.professional_skills.join(", ")} onChange={(event) => setDraftState((current) => current ? { ...current, expertise: { ...current.expertise, professional_skills: commaList(event.target.value) } } : current)} />
                </div>
                <div>
                  <label htmlFor="technical-skills">Second group</label>
                  <textarea id="technical-skills" rows={5} value={draft.expertise.technical_skills.join(", ")} onChange={(event) => setDraftState((current) => current ? { ...current, expertise: { ...current.expertise, technical_skills: commaList(event.target.value) } } : current)} />
                </div>
              </div>
            ) : null}

            {tab === "experience" ? (
              <ExperienceSection entries={draft.experience} onChange={(next) => updateExperienceList("experience", next)} />
            ) : null}

            {tab === "education" ? (
              <div className="stack-gap">
                <RepeatableEducation entries={draft.education} onChange={updateEducation} />
                <RepeatableCertifications entries={draft.certifications} onChange={updateCertifications} />
              </div>
            ) : null}

            {tab === "earlier" ? (
              <ExperienceSection entries={draft.earlier_experience} onChange={(next) => updateExperienceList("earlier_experience", next)} />
            ) : null}

            {tab === "projects" ? (
              <RepeatableProjects entries={draft.projects} onChange={updateProjects} />
            ) : null}
          </section>
        </div>

        <aside className={`panel preview-panel sticky-panel resume-preview-pane ${viewportMode === "editor" ? "mobile-hidden" : ""}`}>
          <div className="toolbar-row tight">
            <div>
              <p className="eyebrow">Preview</p>
              <h2>Preview</h2>
            </div>
            {previewUrl ? <Badge tone="positive">Generated</Badge> : <Badge tone="warning">Not generated</Badge>}
          </div>
          {previewUrl ? (
            <div className="toolbar-row tight">
              <a href={previewUrl} download className="secondary-link">
                Download PDF
              </a>
            </div>
          ) : null}
          {previewUrl ? (
            <iframe className="pdf-frame" title="Resume preview" src={previewUrl} />
          ) : (
            <div className="empty-state compact-empty">
              <h3>No PDF yet</h3>
              <p>Generate to preview and download.</p>
            </div>
          )}
        </aside>
      </section>
    </div>
  );
}

function SectionManager({
  sectionOrder,
  hiddenSections,
  onOrderChange,
  onHiddenChange
}: {
  sectionOrder: string[];
  hiddenSections: string[];
  onOrderChange: (nextOrder: string[]) => void;
  onHiddenChange: (nextHidden: string[]) => void;
}) {
  const safeOrder = [...new Set([...sectionOrder, ...SECTION_OPTIONS])].filter((item) =>
    SECTION_OPTIONS.includes(item)
  );
  const hidden = new Set(hiddenSections.filter((item) => SECTION_OPTIONS.includes(item)));

  function move(index: number, direction: -1 | 1) {
    const nextIndex = index + direction;
    if (nextIndex < 0 || nextIndex >= safeOrder.length) return;
    const next = [...safeOrder];
    const current = next[index];
    next[index] = next[nextIndex];
    next[nextIndex] = current;
    onOrderChange(next);
  }

  return (
    <div className="stack-gap compact">
      {safeOrder.map((section, index) => (
        <div key={section} className="toolbar-row tight">
          <div className="button-row">
            <button type="button" className="secondary-button" onClick={() => move(index, -1)} disabled={index === 0}>
              Up
            </button>
            <button
              type="button"
              className="secondary-button"
              onClick={() => move(index, 1)}
              disabled={index === safeOrder.length - 1}
            >
              Down
            </button>
          </div>
          <span>{SECTION_LABELS[section] ?? section}</span>
          <label className="button-row">
            <input
              type="checkbox"
              checked={!hidden.has(section)}
              onChange={(event) => {
                if (event.target.checked) {
                  hidden.delete(section);
                } else {
                  hidden.add(section);
                }
                onHiddenChange([...hidden]);
              }}
            />
            Show
          </label>
        </div>
      ))}
    </div>
  );
}

function ExperienceSection({
  entries,
  onChange
}: {
  entries: ResumeExperienceEntry[];
  onChange: (next: ResumeExperienceEntry[]) => void;
}) {
  return (
    <div className="stack-gap">
      {entries.map((entry, index) => (
        <div key={`${entry.company}-${index}`} className="panel nested-panel">
          <div className="toolbar-row tight">
            <strong>{entry.title || `Role ${index + 1}`}</strong>
            <button
              type="button"
              className="secondary-button"
              onClick={() => onChange(entries.filter((_, itemIndex) => itemIndex !== index))}
            >
              Remove
            </button>
          </div>
          <div className="form-grid two-col">
            <div>
              <label>Title</label>
              <input value={entry.title} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, title: event.target.value } : item))} />
            </div>
            <div>
              <label>Company</label>
              <input value={entry.company} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, company: event.target.value } : item))} />
            </div>
          </div>
          <div className="form-grid three-col">
            <div>
              <label>Location</label>
              <input value={entry.location} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, location: event.target.value } : item))} />
            </div>
            <div>
              <label>Start date</label>
              <input value={entry.start_date} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, start_date: event.target.value } : item))} />
            </div>
            <div>
              <label>End date</label>
              <input value={entry.end_date} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, end_date: event.target.value } : item))} />
            </div>
          </div>
          <div>
            <label>Description</label>
            <textarea rows={4} value={entry.description} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, description: event.target.value } : item))} />
          </div>
          <div className="stack-gap compact">
            <h3>Bullets</h3>
            {entry.bullets.map((bullet, bulletIndex) => (
              <div key={`${bullet.text}-${bulletIndex}`} className="nested-list-row">
                <input
                  value={bullet.heading || ""}
                  onChange={(event) =>
                    onChange(
                      entries.map((item, itemIndex) =>
                        itemIndex === index
                          ? {
                              ...item,
                              bullets: item.bullets.map((bulletItem, bulletItemIndex) =>
                                bulletItemIndex === bulletIndex
                                  ? { ...bulletItem, heading: event.target.value }
                                  : bulletItem
                              )
                            }
                          : item
                      )
                    )
                  }
                  placeholder="Optional heading"
                />
                <textarea
                  rows={3}
                  value={bullet.text}
                  onChange={(event) =>
                    onChange(
                      entries.map((item, itemIndex) =>
                        itemIndex === index
                          ? {
                              ...item,
                              bullets: item.bullets.map((bulletItem, bulletItemIndex) =>
                                bulletItemIndex === bulletIndex
                                  ? { ...bulletItem, text: event.target.value }
                                  : bulletItem
                              )
                            }
                          : item
                      )
                    )
                  }
                />
              </div>
            ))}
            <button
              type="button"
              className="secondary-button"
              onClick={() =>
                onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, bullets: [...item.bullets, emptyBullet()] } : item))
              }
            >
              Add bullet
            </button>
          </div>
        </div>
      ))}
      <button type="button" className="secondary-button" onClick={() => onChange([...entries, emptyExperience()])}>
        Add experience entry
      </button>
    </div>
  );
}

function RepeatableEducation({ entries, onChange }: { entries: ResumeEducationEntry[]; onChange: (next: ResumeEducationEntry[]) => void; }) {
  return (
    <div className="stack-gap">
      <div className="toolbar-row tight">
        <h2>Education</h2>
        <button type="button" className="secondary-button" onClick={() => onChange([...entries, emptyEducation()])}>
          Add degree
        </button>
      </div>
      {entries.map((entry, index) => (
        <div key={`${entry.school}-${index}`} className="panel nested-panel">
          <div className="toolbar-row tight">
            <strong>{entry.credential || `Degree ${index + 1}`}</strong>
            <button type="button" className="secondary-button" onClick={() => onChange(entries.filter((_, itemIndex) => itemIndex !== index))}>
              Remove
            </button>
          </div>
          <div className="form-grid three-col">
            <div><label>Credential</label><input value={entry.credential} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, credential: event.target.value } : item))} /></div>
            <div><label>School</label><input value={entry.school} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, school: event.target.value } : item))} /></div>
            <div><label>Location / Year</label><input value={`${entry.location}${entry.end_date ? ` | ${entry.end_date}` : ""}`} onChange={(event) => {
              const [location, year] = event.target.value.split("|").map((item) => item.trim());
              onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, location: location || "", end_date: year || "" } : item));
            }} /></div>
          </div>
        </div>
      ))}
    </div>
  );
}

function RepeatableCertifications({ entries, onChange }: { entries: ResumeCertificationEntry[]; onChange: (next: ResumeCertificationEntry[]) => void; }) {
  return (
    <div className="stack-gap">
      <div className="toolbar-row tight">
        <h2>Coursework & certifications</h2>
        <button type="button" className="secondary-button" onClick={() => onChange([...entries, emptyCertification()])}>
          Add coursework / cert
        </button>
      </div>
      {entries.map((entry, index) => (
        <div key={`${entry.program}-${index}`} className="panel nested-panel">
          <div className="toolbar-row tight">
            <strong>{entry.program || `Entry ${index + 1}`}</strong>
            <button type="button" className="secondary-button" onClick={() => onChange(entries.filter((_, itemIndex) => itemIndex !== index))}>
              Remove
            </button>
          </div>
          <div className="form-grid three-col">
            <div><label>Program</label><input value={entry.program} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, program: event.target.value } : item))} /></div>
            <div><label>Organization</label><input value={entry.organization} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, organization: event.target.value } : item))} /></div>
            <div><label>Year</label><input value={entry.year} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, year: event.target.value } : item))} /></div>
          </div>
        </div>
      ))}
    </div>
  );
}

function RepeatableProjects({ entries, onChange }: { entries: ResumeProjectEntry[]; onChange: (next: ResumeProjectEntry[]) => void; }) {
  return (
    <div className="stack-gap">
      <div className="toolbar-row tight">
        <h2>Projects</h2>
        <button type="button" className="secondary-button" onClick={() => onChange([...entries, emptyProject()])}>
          Add project
        </button>
      </div>
      {entries.map((entry, index) => (
        <div key={`${entry.name}-${index}`} className="panel nested-panel">
          <div className="toolbar-row tight">
            <strong>{entry.name || `Project ${index + 1}`}</strong>
            <button type="button" className="secondary-button" onClick={() => onChange(entries.filter((_, itemIndex) => itemIndex !== index))}>
              Remove
            </button>
          </div>
          <div className="form-grid three-col">
            <div><label>Name</label><input value={entry.name} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, name: event.target.value } : item))} /></div>
            <div><label>Meta</label><input value={entry.meta || ""} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, meta: event.target.value } : item))} /></div>
            <div><label>Link</label><input value={entry.link || ""} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, link: event.target.value } : item))} /></div>
          </div>
          <div>
            <label>Description</label>
            <textarea rows={4} value={entry.description || ""} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, description: event.target.value } : item))} />
          </div>
          <div>
            <label>Bullets</label>
            <textarea rows={4} value={(entry.bullets || []).join("\n")} onChange={(event) => onChange(entries.map((item, itemIndex) => itemIndex === index ? { ...item, bullets: event.target.value.split("\n").map((bullet) => bullet.trim()).filter(Boolean) } : item))} />
          </div>
        </div>
      ))}
    </div>
  );
}
