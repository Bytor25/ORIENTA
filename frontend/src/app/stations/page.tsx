import { PageHeader } from "@/components/layout/page-header";
import { StationsClient } from "@/features/stations/components/StationsClient";

export default function StationsPage() {
  return (
    <div className="space-y-6">
      <PageHeader title="Estaciones" />
      <StationsClient />
    </div>
  );
}
