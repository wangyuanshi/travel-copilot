import { Workbench } from "@/components/workbench";

export default async function CasePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <Workbench caseId={id} />;
}
