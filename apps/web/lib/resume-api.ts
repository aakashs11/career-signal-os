import {
  ResumeContent,
  ResumeDocument,
  ResumeDocumentIndex,
  ResumeGenerateResult,
} from "@/lib/types";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`Request failed (${response.status}): ${detail}`);
  }

  return (await response.json()) as T;
}

export async function listResumesLocal(): Promise<ResumeDocumentIndex[]> {
  return request<ResumeDocumentIndex[]>("/api/resume-studio/resumes");
}

export async function getResumeLocal(resumeId: string): Promise<ResumeDocument> {
  return request<ResumeDocument>(`/api/resume-studio/resumes/${resumeId}`);
}

export async function updateResumeLocal(
  resumeId: string,
  payload: Record<string, unknown>
): Promise<ResumeDocument> {
  return request<ResumeDocument>(`/api/resume-studio/resumes/${resumeId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function saveAsResumeLocal(
  resumeId: string,
  payload: {
    display_name: string;
    content: ResumeContent;
    template_style?: string;
    linked_opportunity_id?: string | null;
  }
): Promise<ResumeDocument> {
  return request<ResumeDocument>(`/api/resume-studio/resumes/${resumeId}/save-as`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function generateResumeLocal(resumeId: string): Promise<ResumeGenerateResult> {
  return request<ResumeGenerateResult>(`/api/resume-studio/resumes/${resumeId}/generate`, {
    method: "POST",
  });
}

export function resumePdfUrlLocal(resumeId: string): string {
  return `/api/resume-studio/resumes/${resumeId}/pdf`;
}
