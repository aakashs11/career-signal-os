import { OpportunityWorkspace } from "@/components/opportunity-workspace";

export default async function OpportunityRoute({
  params
}: {
  params: Promise<{ opportunityId: string }>;
}) {
  const { opportunityId } = await params;
  return <OpportunityWorkspace opportunityId={opportunityId} />;
}
