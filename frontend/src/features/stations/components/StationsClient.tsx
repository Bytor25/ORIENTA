"use client";

import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { adminGet } from "@/api/admin";
import { publicApi } from "@/api/services/public";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { StaleNotice } from "@/components/ui/IndicativeNotice";
import { FieldLabel, inputClass } from "@/components/ui/form";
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
  const [search, setSearch] = useState("");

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

  const term = search.trim().toLowerCase();
  const shown = term
    ? stations.filter((s) =>
        [s.name, s.code, s.address ?? ""].some((text) => text.toLowerCase().includes(term)),
      )
    : stations;
  const total = stations.length + (hidden?.length ?? 0);

  return (
    <div className="space-y-8">
      <StaleNotice show={stale} />
      <HistoryChart stations={stations} catalog={catalog} />

      <section aria-labelledby="todas-las-estaciones" className="space-y-4">
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <h2 id="todas-las-estaciones" className="text-2xl font-bold leading-8 text-ink">
              Todas las estaciones
            </h2>
            <p className="text-base leading-6 text-ink-soft">
              {total} {total === 1 ? "estación" : "estaciones"}
            </p>
          </div>
          <label className="block md:w-[360px]">
            <FieldLabel>Buscar estación</FieldLabel>
            <span className="relative block">
              <Search
                size={20}
                aria-hidden="true"
                className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-soft"
              />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Nombre, ID o dirección"
                className={`${inputClass} pl-10`}
              />
            </span>
          </label>
        </div>
        {shown.length === 0 && stations.length > 0 ? (
          <EmptyState
            title="No hay estaciones para esta búsqueda"
            message="Prueba con otro nombre, ID o dirección."
          />
        ) : (
          <div className="grid items-start gap-5 md:grid-cols-2 xl:grid-cols-3 max-md:gap-0 max-md:border-t max-md:border-line">
            {shown.map((station) => (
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
        )}
      </section>

      <ReadingsTable stations={stations} catalog={catalog} />
    </div>
  );
}
