import { ResumeEditorPage } from "@/components/resume-editor-page";

export default async function ResumeEditorRoute({
  params
}: {
  params: Promise<{ resumeId: string }>;
}) {
  const { resumeId } = await params;
  return <ResumeEditorPage key={resumeId} resumeId={resumeId} />;
}
