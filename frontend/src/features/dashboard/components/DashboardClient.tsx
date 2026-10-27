"use client";

import { useEffect, useState } from "react";
import {
  Activity,
  Cloud,
  Droplets,
  RadioTower,
  Thermometer,
  TriangleAlert,
  WifiOff,
  Wind,
} from "lucide-react";
import { TimeSeriesChart } from "@/components/charts/TimeSeriesChart";
import { StationCard } from "@/features/stations/components/StationCard";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { measurementsApi } from "@/api/services/measurements";
import { stationsApi } from "@/api/services/stations";
import type { DashboardSummary, Measurement, Station } from "@/types";

export function DashboardClient() {
  const [data, setData] = useState<{
    summary: DashboardSummary;
    stations: Station[];
    history: Measurement[];
  }>();
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    Promise.all([
      stationsApi.summary(controller.signal),
      stationsApi.list(controller.signal),
    ])
      .then(async ([summary, stations]) => ({
        summary,
        stations,
        history: stations[0]
          ? await measurementsApi.history(
              stations[0].id,
              "24h",
              controller.signal,
            )
          : [],
      }))
      .then(setData)
      .catch((e: Error) => {
        if (e.name !== "AbortError") setError(e.message);
      });

    return () => controller.abort();
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!data) return <LoadingState label="Sincronizando estaciones..." />;

  const { summary, stations, history } = data;

  const status = [
    {
      label: "Total",
      value: summary.total_stations,
      icon: RadioTower,
      color: "text-slate-700 bg-slate-100",
    },
    {
      label: "Activas",
      value: summary.active_stations,
      icon: Activity,
      color: "text-emerald-700 bg-emerald-100",
    },
    {
      label: "Advertencia",
      value: summary.warning_stations,
      icon: TriangleAlert,
      color: "text-amber-700 bg-amber-100",
    },
    {
      label: "Offline",
      value: summary.offline_stations,
      icon: WifiOff,
      color: "text-rose-700 bg-rose-100",
    },
  ];

  const metrics = [
    {
      label: "Temperatura",
      value: summary.average_temperature,
      unit: "degC",
      icon: Thermometer,
    },
    {
      label: "Humedad",
      value: summary.average_humidity,
      unit: "%",
      icon: Droplets,
    },
    { label: "CO2", value: summary.average_co2, unit: "ppm", icon: Cloud },
    {
      label: "PM2.5",
      value: summary.average_pm25,
      unit: "ug/m3",
      icon: Wind,
    },
    {
      label: "PM10",
      value: summary.average_pm10,
      unit: "ug/m3",
      icon: Wind,
    },
  ];

  return (
    <div className="space-y-8">
      <section>
        <p className="text-sm font-semibold text-leaf">CENTRO DE MONITOREO</p>
        <h1 className="mt-1 text-3xl font-bold tracking-tight sm:text-4xl">
          Panorama ambiental
        </h1>
        <p className="mt-2 max-w-2xl text-slate-500">
          Estado operativo y condiciones ambientales de la red en tiempo real.
        </p>
      </section>

      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {status.map(({ label, value, icon: Icon, color }) => (
          <Card key={label} className="flex items-center gap-4 p-4">
            <span
              className={`grid h-10 w-10 place-items-center rounded-xl ${color}`}
            >
              <Icon size={19} />
            </span>
            <div>
              <strong className="block text-2xl">{value}</strong>
              <span className="text-xs text-slate-500">{label}</span>
            </div>
          </Card>
        ))}
      </section>

      <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        {metrics.map(({ label, value, unit, icon: Icon }) => (
          <Card key={label} className="p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Icon size={17} />
              <span className="text-xs font-medium">{label}</span>
            </div>
            <p className="mt-3 text-2xl font-bold">
              {value ?? "-"}{" "}
              <small className="text-xs font-medium text-slate-400">{unit}</small>
            </p>
          </Card>
        ))}
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.5fr_1fr]">
        <Card>
          <div className="mb-4">
            <h2 className="font-bold">Tendencia de las ultimas 24 horas</h2>
            <p className="text-sm text-slate-400">{stations[0]?.name}</p>
          </div>
          {history.length ? (
            <TimeSeriesChart data={history} compact />
          ) : (
            <EmptyState message="No hay mediciones historicas" />
          )}
        </Card>

        <div className="space-y-3">
          <h2 className="font-bold">Estado de la red</h2>
          {stations.slice(0, 3).map((station) => (
            <StationCard station={station} key={station.id} />
          ))}
        </div>
      </section>
    </div>
  );
}