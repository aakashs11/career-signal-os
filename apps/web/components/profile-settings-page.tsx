"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useMemo, useState } from "react";

import { getProfile, updateProfile } from "@/lib/api";
import { SectionIntro } from "@/components/ui";
import { Skeleton } from "@/components/skeleton";

function linesToArray(value: string): string[] {
  return value
    .split("\n")
    .map((item) => item.trim())
    .filter(Boolean);
}

function arrayToLines(value: string[]): string {
  return value.join("\n");
}

export function ProfileSettingsPage() {
  const queryClient = useQueryClient();
  const profileQuery = useQuery({ queryKey: ["profile"], queryFn: getProfile });
  const [draft, setDraft] = useState<{
    name: string;
    headline: string;
    current_role: string;
    strengths: string;
    priorities: string;
    dealbreakers: string;
    preferred_locations: string;
  } | null>(null);

  const form = useMemo(
    () =>
      draft ?? {
        name: profileQuery.data?.name ?? "",
        headline: profileQuery.data?.headline ?? "",
        current_role: profileQuery.data?.current_role ?? "",
        strengths: arrayToLines(profileQuery.data?.strengths ?? []),
        priorities: arrayToLines(profileQuery.data?.priorities ?? []),
        dealbreakers: arrayToLines(profileQuery.data?.dealbreakers ?? []),
        preferred_locations: arrayToLines(profileQuery.data?.preferred_locations ?? [])
      },
    [draft, profileQuery.data]
  );

  function updateForm(field: keyof NonNullable<typeof draft>, value: string) {
    setDraft((current) => ({
      ...(current ?? form),
      [field]: value
    }));
  }

  const emptyForm = {
    name: "",
    headline: "",
    current_role: "",
    strengths: "",
    priorities: "",
    dealbreakers: "",
    preferred_locations: ""
  };

  const mutation = useMutation({
    mutationFn: () =>
      updateProfile({
        name: form.name,
        headline: form.headline,
        current_role: form.current_role,
        strengths: linesToArray(form.strengths),
        priorities: linesToArray(form.priorities),
        dealbreakers: linesToArray(form.dealbreakers),
        preferred_locations: linesToArray(form.preferred_locations),
        default_resume_id: profileQuery.data?.default_resume_id ?? null
      }),
    onSuccess: async () => {
      setDraft(null);
      await queryClient.invalidateQueries({ queryKey: ["profile"] });
    }
  });

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await mutation.mutateAsync();
  }

  if (profileQuery.isLoading) {
    return (
      <div className="page-stack">
        <Skeleton className="skeleton-line large" />
        <Skeleton className="skeleton-panel" />
      </div>
    );
  }

  if (profileQuery.isError) {
    return (
      <div className="page-stack">
        <SectionIntro
          eyebrow="Profile"
          title="Profile signals"
          copy="Used for fit checks, risk detection, and location matching."
        />
        <section className="setup-callout" role="alert">
          <div>
            <p className="eyebrow">Setup check</p>
            <h3>Profile API is not reachable</h3>
            <p>
              Start the API with <code>./scripts/run_local.sh dev</code> and confirm{" "}
              <code>NEXT_PUBLIC_API_BASE_URL</code> points at the same host and port.
            </p>
          </div>
        </section>
      </div>
    );
  }

  return (
    <div className="page-stack">
      <SectionIntro
        eyebrow="Profile"
        title="Profile signals"
        copy="Used for fit checks, risk detection, and location matching."
      />
      <form className="panel stack-gap" onSubmit={onSubmit}>
        <div className="form-grid two-col">
          <div>
            <label htmlFor="name">Name</label>
            <input id="name" value={profileQuery.data ? form.name : emptyForm.name} onChange={(event) => updateForm("name", event.target.value)} />
          </div>
          <div>
            <label htmlFor="current-role">Current role</label>
            <input id="current-role" value={profileQuery.data ? form.current_role : emptyForm.current_role} onChange={(event) => updateForm("current_role", event.target.value)} />
          </div>
        </div>
        <div>
          <label htmlFor="headline">Headline</label>
          <input id="headline" value={profileQuery.data ? form.headline : emptyForm.headline} onChange={(event) => updateForm("headline", event.target.value)} />
        </div>
        <details className="focus-disclosure" open>
          <summary>Fit inputs</summary>
          <div className="form-grid two-col">
            <div>
              <label htmlFor="strengths">Strengths</label>
              <textarea id="strengths" rows={5} value={profileQuery.data ? form.strengths : emptyForm.strengths} onChange={(event) => updateForm("strengths", event.target.value)} />
            </div>
            <div>
              <label htmlFor="priorities">Priorities</label>
              <textarea id="priorities" rows={5} value={profileQuery.data ? form.priorities : emptyForm.priorities} onChange={(event) => updateForm("priorities", event.target.value)} />
            </div>
          </div>
        </details>
        <details className="focus-disclosure">
          <summary>Constraints</summary>
          <div className="form-grid two-col">
            <div>
              <label htmlFor="dealbreakers">Dealbreakers</label>
              <textarea id="dealbreakers" rows={5} value={profileQuery.data ? form.dealbreakers : emptyForm.dealbreakers} onChange={(event) => updateForm("dealbreakers", event.target.value)} />
            </div>
            <div>
              <label htmlFor="locations">Preferred locations</label>
              <textarea id="locations" rows={5} value={profileQuery.data ? form.preferred_locations : emptyForm.preferred_locations} onChange={(event) => updateForm("preferred_locations", event.target.value)} />
            </div>
          </div>
        </details>
        <div className="toolbar-row tight">
          <button type="submit" disabled={mutation.isPending}>
            {mutation.isPending ? "Saving..." : "Save profile"}
          </button>
        </div>
      </form>
    </div>
  );
}
