import { PageHeader } from "@/components/layout/page-header";
import { DashboardClient } from "@/features/dashboard/components/DashboardClient";

export default function HomePage() {
  return (
    <div className="space-y-6">
      <PageHeader title="Mapa de estaciones" />
      <DashboardClient />
    </div>
  );
}
