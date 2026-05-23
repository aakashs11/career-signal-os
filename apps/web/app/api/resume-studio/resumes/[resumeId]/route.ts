import { NextRequest, NextResponse } from "next/server";

import { getResume, updateResume } from "@/app/api/resume-studio/_lib/repository";

export const runtime = "nodejs";

export async function GET(
  _request: NextRequest,
  { params }: { params: Promise<{ resumeId: string }> }
) {
  const { resumeId } = await params;
  const resume = await getResume(resumeId);
  if (!resume) {
    return NextResponse.json({ detail: "Resume not found" }, { status: 404 });
  }
  return NextResponse.json(resume);
}

export async function PUT(
  request: NextRequest,
  { params }: { params: Promise<{ resumeId: string }> }
) {
  const { resumeId } = await params;
  const payload = (await request.json()) as {
    display_name?: string | null;
    template_style?: "professional" | "classic" | "jake_new" | null;
    linked_opportunity_id?: string | null;
    content?: Record<string, unknown>;
  };

  if (!payload.content || typeof payload.content !== "object") {
    return NextResponse.json({ detail: "content is required" }, { status: 400 });
  }

  const updated = await updateResume(resumeId, {
    display_name: payload.display_name,
    template_style: payload.template_style,
    linked_opportunity_id: payload.linked_opportunity_id,
    content: payload.content,
  });

  if (!updated) {
    return NextResponse.json({ detail: "Resume not found" }, { status: 404 });
  }

  return NextResponse.json(updated);
}
