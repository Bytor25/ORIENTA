"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { MapPin } from "lucide-react";
import { publicApi } from "@/api/services/public";
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { IndicativeNotice, StaleNotice } from "@/components/ui/IndicativeNotice";
import { SensorBadge, StationBadge } from "@/components/status/StationBadge";
import { HistoryChart } from "@/features/stations/components/HistoryChart";
import { ReadingsTable } from "@/features/stations/components/ReadingsTable";
import { useAutoRefresh } from "@/lib/useAutoRefresh";
import { formatDate, formatNumber } from "@/lib/utils";
import type { CatalogSensor } from "@/types/public";

const LocationMap = dynamic(() => import("@/features/map/components/LocationMap"), {
  ssr: false,
  loading: () => <div className="h-56 w-full animate-pulse rounded-2xl bg-slate-100" />,
});

export function StationDetailClient({ id }: { id: string }) {
  const {
    data: station,
    error,
    stale,
    hasData,
  } = useAutoRefresh((signal) => publicApi.station(id, signal), [id]);
  const [catalog, setCatalog] = useState<CatalogSensor[]>([]);

  useEffect(() => {
    const controller = new AbortController();
    publicApi
      .catalog(controller.signal)
      .then(setCatalog)
      .catch(() => undefined);
    return () => controller.abort();
  }, []);

  if (!hasData && error) {
    return (
      <ErrorState
        message={
          error === "Estación no encontrada"
            ? "Esta estación no existe o no está disponible."
            : error
        }
      />
    );
  }
  if (!station) return <LoadingState label="Consultando estación…" />;

  const hasLocation = station.latitude !== null && station.longitude !== null;

  return (
    <div className="space-y-7">
      <StaleNotice show={stale} />
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm font-semibold text-leaf">{station.code}</p>
          <h1 className="mt-1 text-3xl font-bold">{station.name}</h1>
          <p className="mt-2 flex items-center gap-2 text-sm text-slate-500">
            <MapPin size={15} />
            {station.address ?? "Sin dirección registrada"}
            {hasLocation && (
              <>
                {" "}
                · {station.latitude}, {station.longitude}
              </>
            )}
          </p>
          {station.description && (
            <p className="mt-2 max-w-2xl text-sm text-slate-600">{station.description}</p>
          )}
        </div>
        <div className="flex items-center gap-3">
          <StationBadge state={station.state} level={station.alert_level} />
          <span className="text-xs text-slate-500">
            Último envío: {formatDate(station.last_message_at)}
          </span>
        </div>
      </header>

      {hasLocation && (
        <LocationMap
          label={`Ubicación de ${station.name}`}
          latitude={station.latitude}
          longitude={station.longitude}
          className="z-0 h-56 w-full overflow-hidden rounded-2xl border border-emerald-950/5 shadow-card"
        />
      )}

      {station.last_message_at === null && (
        <p className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600">
          Esta estación aún no ha recibido datos.
        </p>
      )}

      {station.alerts.length > 0 && (
        <p className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          Variables en alerta:{" "}
          {station.alerts
            .map((a) => `${a.variable} (${a.level === "Critical" ? "crítica" : "advertencia"})`)
            .join(", ")}
        </p>
      )}

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {station.sensors.map((sensor) => (
          <Card key={sensor.key} className="p-4">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-bold">{sensor.name}</h2>
              <SensorBadge state={sensor.state} />
            </div>
            {sensor.values.length === 0 ? (
              <p className="mt-3 text-sm text-slate-400">Sin lecturas todavía</p>
            ) : (
              <dl className="mt-3 space-y-1.5">
                {sensor.values.map((v) => (
                  <div
                    key={v.variable}
                    className="flex items-baseline justify-between gap-3 text-sm"
                  >
                    <dt className="text-slate-500">{v.name}</dt>
                    <dd className="font-semibold">
                      {formatNumber(v.value)}{" "}
                      <small className="font-normal text-slate-400">{v.unit}</small>
                    </dd>
                  </div>
                ))}
              </dl>
            )}
          </Card>
        ))}
      </section>

      <HistoryChart stations={[station]} catalog={catalog} fixedStation={station.code} />
      <ReadingsTable stations={[station]} catalog={catalog} fixedStation={station.code} />
      <IndicativeNotice />
    </div>
  );
}
