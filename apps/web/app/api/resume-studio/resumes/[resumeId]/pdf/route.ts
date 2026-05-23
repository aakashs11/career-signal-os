import { NextRequest, NextResponse } from "next/server";

import { readResumePdf } from "@/app/api/resume-studio/_lib/repository";

export const runtime = "nodejs";

export async function GET(
  _request: NextRequest,
  { params }: { params: Promise<{ resumeId: string }> }
) {
  const { resumeId } = await params;
  const result = await readResumePdf(resumeId);
  if (!result) {
    return NextResponse.json({ detail: "PDF not found" }, { status: 404 });
  }
  return new NextResponse(result.buffer, {
    status: 200,
    headers: {
      "Content-Type": "application/pdf",
      "Content-Disposition": `inline; filename=\"${result.name}\"`,
      "Cache-Control": "no-store",
    },
  });
}
