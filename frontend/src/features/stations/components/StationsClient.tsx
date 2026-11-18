"use client";

import { useEffect, useState } from "react";
import { publicApi } from "@/api/services/public";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { IndicativeNotice, StaleNotice } from "@/components/ui/IndicativeNotice";
import { StationCard } from "@/features/stations/components/StationCard";
import { HistoryChart } from "@/features/stations/components/HistoryChart";
import { ReadingsTable } from "@/features/stations/components/ReadingsTable";
import { useAutoRefresh } from "@/lib/useAutoRefresh";
import type { CatalogSensor } from "@/types/public";

export function StationsClient() {
  const {
    data: stations,
    error,
    stale,
    hasData,
  } = useAutoRefresh((signal) => publicApi.stations(signal));
  const [catalog, setCatalog] = useState<CatalogSensor[]>([]);

  useEffect(() => {
    const controller = new AbortController();
    publicApi
      .catalog(controller.signal)
      .then(setCatalog)
      .catch(() => undefined);
    return () => controller.abort();
  }, []);

  if (!hasData && error) return <ErrorState message={error} />;
  if (!stations) return <LoadingState />;
  if (!stations.length) return <EmptyState message="Aún no hay estaciones registradas" />;

  return (
    <div className="space-y-6">
      <StaleNotice show={stale} />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {stations.map((station) => (
          <StationCard key={station.code} station={station} />
        ))}
      </div>
      <HistoryChart stations={stations} catalog={catalog} />
      <ReadingsTable stations={stations} catalog={catalog} />
      <IndicativeNotice />
    </div>
  );
}
