import { NextRequest, NextResponse } from "next/server";

import { generateResume } from "@/app/api/resume-studio/_lib/repository";

export const runtime = "nodejs";

export async function POST(
  _request: NextRequest,
  { params }: { params: Promise<{ resumeId: string }> }
) {
  const { resumeId } = await params;
  try {
    const result = await generateResume(resumeId);
    if (!result) {
      return NextResponse.json({ detail: "Resume not found" }, { status: 404 });
    }
    return NextResponse.json(result);
  } catch (error) {
    return NextResponse.json(
      { detail: error instanceof Error ? error.message : "Failed to generate PDF" },
      { status: 500 }
    );
  }
}
