import { StationFormClient } from "@/features/admin/StationFormClient";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <StationFormClient id={Number(id)} />;
}
