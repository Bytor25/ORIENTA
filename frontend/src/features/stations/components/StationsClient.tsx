"use client";

import { useEffect, useState } from "react";
import { adminGet } from "@/api/admin";
import { publicApi } from "@/api/services/public";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { IndicativeNotice, StaleNotice } from "@/components/ui/IndicativeNotice";
import { useAuth } from "@/features/admin/AuthProvider";
import { StationCard } from "@/features/stations/components/StationCard";
import {
  HiddenStationCard,
  type HiddenStation,
} from "@/features/stations/components/HiddenStationCard";
import { HistoryChart } from "@/features/stations/components/HistoryChart";
import { ReadingsTable } from "@/features/stations/components/ReadingsTable";
import { useAutoRefresh } from "@/lib/useAutoRefresh";
import type { CatalogSensor } from "@/types/public";

export function StationsClient() {
  const { admin } = useAuth();
  // Se incrementa al mostrar una estación oculta para recargar ambas listas.
  const [changes, setChanges] = useState(0);
  const adminEmail = admin?.email ?? null;
  const { data: hidden } = useAutoRefresh<HiddenStation[]>(
    (signal) =>
      adminEmail
        ? adminGet<HiddenStation[]>("/admin/hidden-stations", signal)
        : Promise.resolve([]),
    [adminEmail, changes],
  );
  const {
    data: stations,
    error,
    stale,
    hasData,
  } = useAutoRefresh((signal) => publicApi.stations(signal), [changes]);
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
  if (!stations.length && !hidden?.length)
    return <EmptyState message="Aún no hay estaciones registradas" />;

  return (
    <div className="space-y-6">
      <StaleNotice show={stale} />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {stations.map((station) => (
          <StationCard key={station.code} station={station} />
        ))}
        {(hidden ?? []).map((station) => (
          <HiddenStationCard
            key={station.code}
            station={station}
            onChanged={() => setChanges((n) => n + 1)}
          />
        ))}
      </div>
      <HistoryChart stations={stations} catalog={catalog} />
      <ReadingsTable stations={stations} catalog={catalog} />
      <IndicativeNotice />
    </div>
  );
}
