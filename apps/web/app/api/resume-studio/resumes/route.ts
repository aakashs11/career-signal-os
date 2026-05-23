import { NextResponse } from "next/server";

import { listResumes } from "@/app/api/resume-studio/_lib/repository";

export const runtime = "nodejs";

export async function GET() {
  try {
    const items = await listResumes();
    return NextResponse.json(items);
  } catch (error) {
    return NextResponse.json(
      { detail: error instanceof Error ? error.message : "Failed to list resumes" },
      { status: 500 }
    );
  }
}
