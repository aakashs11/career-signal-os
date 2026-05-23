import { NextRequest, NextResponse } from "next/server";

import { saveAsResume } from "@/app/api/resume-studio/_lib/repository";

export const runtime = "nodejs";

export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ resumeId: string }> }
) {
  const { resumeId } = await params;
  const payload = (await request.json()) as {
    display_name?: string;
    content?: Record<string, unknown>;
    template_style?: "professional" | "classic" | "jake_new";
    linked_opportunity_id?: string | null;
  };

  if (!payload.display_name?.trim()) {
    return NextResponse.json({ detail: "display_name is required" }, { status: 400 });
  }
  if (!payload.content || typeof payload.content !== "object") {
    return NextResponse.json({ detail: "content is required" }, { status: 400 });
  }

  try {
    const created = await saveAsResume(resumeId, {
      display_name: payload.display_name,
      content: payload.content,
      template_style: payload.template_style,
      linked_opportunity_id: payload.linked_opportunity_id ?? null,
    });
    if (!created) {
      return NextResponse.json({ detail: "Resume not found" }, { status: 404 });
    }
    return NextResponse.json(created, { status: 201 });
  } catch (error) {
    return NextResponse.json(
      { detail: error instanceof Error ? error.message : "Save As failed" },
      { status: 400 }
    );
  }
}
