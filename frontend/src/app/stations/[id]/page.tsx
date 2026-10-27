import { StationDetailClient } from "@/features/stations/components/StationDetailClient";

export default async function StationDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <StationDetailClient id={id} />;
}
