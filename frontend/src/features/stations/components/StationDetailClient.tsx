"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { Clock, MapPin } from "lucide-react";
import { publicApi } from "@/api/services/public";
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { PageHeader } from "@/components/layout/page-header";
import { StaleNotice } from "@/components/ui/IndicativeNotice";
import { SensorBadge, StationBadge, StationLevel } from "@/components/status/StationBadge";
import { HistoryChart } from "@/features/stations/components/HistoryChart";
import { ReadingsTable } from "@/features/stations/components/ReadingsTable";
import { useAutoRefresh } from "@/lib/useAutoRefresh";
import { formatDateTime, formatNumber } from "@/lib/utils";
import type { CatalogSensor } from "@/types/public";

const LocationMap = dynamic(() => import("@/features/map/components/LocationMap"), {
  ssr: false,
  loading: () => <div className="h-56 w-full animate-pulse rounded-xl bg-line" />,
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
    <div className="space-y-6">
      <StaleNotice show={stale} />
      <PageHeader
        title={station.name}
        back={{ href: "/stations", label: "Estaciones" }}
        badge={<StationBadge state={station.state} />}
        meta={
          <>
            <span className="text-sm leading-5 text-ink-soft">ID {station.code}</span>
            <span className="flex items-center gap-2 text-sm leading-5 text-ink-soft">
              <MapPin size={18} aria-hidden="true" />
              {station.address ?? "Sin dirección registrada"}
              {hasLocation && ` · ${station.latitude}, ${station.longitude}`}
            </span>
            <StationLevel station={station} />
            <span className="flex items-center gap-2 text-sm leading-5 text-ink-soft">
              <Clock size={18} aria-hidden="true" />
              Último dato: {formatDateTime(station.last_message_at)}
            </span>
          </>
        }
      />
      {station.description && <p className="max-w-3xl text-base text-ink">{station.description}</p>}

      {station.last_message_at === null && (
        <p className="rounded-xl bg-cream px-4 py-3 text-base text-ink">
          Esta estación aún no ha recibido datos.
        </p>
      )}

      <Card className="p-4 md:p-6">
        <h2 className="text-xl font-bold leading-7 text-ink">Sensores</h2>
        <ul className="mt-4 grid gap-x-8 gap-y-0 md:grid-cols-2 md:gap-y-4 xl:grid-cols-3 max-md:divide-y max-md:divide-line">
          {station.sensors.map((sensor) => (
            <li key={sensor.key} className="max-md:py-3 max-md:first:pt-0">
              <div className="flex items-start justify-between gap-3">
                <p className="text-base font-bold leading-6 text-ink">{sensor.name}</p>
                <SensorBadge state={sensor.state} />
              </div>
              {sensor.values.length === 0 ? (
                <p className="text-base leading-6 text-ink-soft">Sin lecturas todavía</p>
              ) : (
                <dl className="mt-1 space-y-0.5 text-base leading-6">
                  {sensor.values.map((v) => (
                    <div key={v.variable} className="flex items-baseline justify-between gap-3">
                      <dt className="text-ink-soft">{v.name}</dt>
                      <dd className="font-bold text-ink">
                        {formatNumber(v.value)}{" "}
                        <small className="text-sm font-normal text-ink-soft">{v.unit}</small>
                      </dd>
                    </div>
                  ))}
                </dl>
              )}
            </li>
          ))}
        </ul>
      </Card>

      <HistoryChart stations={[station]} catalog={catalog} fixedStation={station.code} />
      <ReadingsTable stations={[station]} catalog={catalog} fixedStation={station.code} />

      {hasLocation && (
        <LocationMap
          label={`Ubicación de ${station.name}`}
          latitude={station.latitude}
          longitude={station.longitude}
          className="z-0 h-56 w-full overflow-hidden rounded-xl border border-line"
        />
      )}
    </div>
  );
}
