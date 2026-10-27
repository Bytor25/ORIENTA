"use client";

import { useEffect, useState } from "react";
import {
  Battery,
  Cloud,
  Droplets,
  MapPin,
  Thermometer,
  Wind,
} from "lucide-react";
import { AirQualityBarChart } from "@/components/charts/AirQualityBarChart";
import { TimeSeriesChart } from "@/components/charts/TimeSeriesChart";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { StatusBadge } from "@/components/status/StatusBadge";
import { cn, formatDate } from "@/lib/utils";
import { measurementsApi } from "@/api/services/measurements";
import { stationsApi } from "@/api/services/stations";
import type { Measurement, Station, TimeRange } from "@/types";

const ranges: { key: TimeRange; label: string }[] = [
  { key: "24h", label: "24 horas" },
  { key: "7d", label: "7 dias" },
  { key: "30d", label: "30 dias" },
];

export function StationDetailClient({ id }: { id: string }) {
  const [station, setStation] = useState<Station>();
  const [latest, setLatest] = useState<Measurement>();
  const [history, setHistory] = useState<Measurement[]>();
  const [range, setRange] = useState<TimeRange>("24h");
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      stationsApi.get(id, controller.signal),
      measurementsApi.latest(id, controller.signal),
    ])
      .then(([stationData, latestData]) => {
        setStation(stationData);
        setLatest(latestData);
      })
      .catch((e: Error) => {
        if (e.name !== "AbortError") setError(e.message);
      });
    return () => controller.abort();
  }, [id]);

  useEffect(() => {
    const controller = new AbortController();
    setHistory(undefined);
    measurementsApi
      .history(id, range, controller.signal)
      .then(setHistory)
      .catch((e: Error) => {
        if (e.name !== "AbortError") setError(e.message);
      });
    return () => controller.abort();
  }, [id, range]);

  if (error) return <ErrorState message={error} />;
  if (!station || !latest)
    return <LoadingState label="Consultando estacion..." />;

  const metrics = [
    {
      key: "temperature",
      label: "Temperatura",
      value: latest.temperature,
      unit: "degC",
      icon: Thermometer,
    },
    {
      key: "humidity",
      label: "Humedad",
      value: latest.humidity,
      unit: "%",
      icon: Droplets,
    },
    { key: "co2", label: "CO2", value: latest.co2, unit: "ppm", icon: Cloud },
    {
      key: "pm25",
      label: "PM2.5",
      value: latest.pm25,
      unit: "ug/m3",
      icon: Wind,
    },
    {
      key: "pm10",
      label: "PM10",
      value: latest.pm10,
      unit: "ug/m3",
      icon: Wind,
    },
  ];

  return (
    <div className="space-y-7">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm font-semibold text-leaf">DETALLE DE ESTACION</p>
          <h1 className="mt-1 text-3xl font-bold">{station.name}</h1>
          <p className="mt-2 flex items-center gap-2 text-sm text-slate-500">
            <MapPin size={15} />
            {station.location.description} · {station.location.latitude},{" "}
            {station.location.longitude}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <StatusBadge status={station.status} />
          <span className="text-xs text-slate-400">
            {formatDate(station.last_update)}
          </span>
        </div>
      </header>

      <section className="grid grid-cols-2 gap-3 lg:grid-cols-3 xl:grid-cols-6">
        {metrics.map(({ key, label, value, unit, icon: Icon }) => (
          <Card key={key} className="p-4">
            <Icon className="text-leaf" size={18} />
            <p className="mt-4 text-xs text-slate-500">{label}</p>
            <p className="mt-1 text-xl font-bold">
              {value ?? "-"}{" "}
              <small className="text-[10px] text-slate-400">{unit}</small>
            </p>
          </Card>
        ))}

        <Card className="p-4">
          <Battery className="text-leaf" size={18} />
          <p className="mt-4 text-xs text-slate-500">Bateria</p>
          <p className="mt-1 text-xl font-bold">
            {String(latest.extra_variables.battery ?? "-")} {" "}
            <small className="text-[10px] text-slate-400">%</small>
          </p>
        </Card>
      </section>

      <div className="flex w-fit rounded-xl bg-white p-1 shadow-sm">
        {ranges.map((item) => (
          <button
            key={item.key}
            onClick={() => setRange(item.key)}
            className={cn(
              "rounded-lg px-4 py-2 text-xs font-semibold transition",
              range === item.key
                ? "bg-ink text-white"
                : "text-slate-500 hover:text-ink",
            )}
          >
            {item.label}
          </button>
        ))}
      </div>

      {!history ? (
        <LoadingState label="Actualizando graficas..." />
      ) : history.length === 0 ? (
        <EmptyState message="No hay mediciones para este rango" />
      ) : (
        <>
          <section className="grid gap-5 xl:grid-cols-2">
            <Card>
              <h2 className="mb-4 font-bold">Temperatura y humedad</h2>
              <TimeSeriesChart data={history} />
            </Card>
            <Card>
              <h2 className="mb-4 font-bold">Material particulado</h2>
              <AirQualityBarChart data={history} />
            </Card>
          </section>

          <Card className="overflow-hidden p-0">
            <div className="border-b border-slate-100 p-5">
              <h2 className="font-bold">Ultimas mediciones</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[700px] text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-400">
                  <tr>
                    {["Fecha", "Temp.", "Humedad", "CO2", "PM2.5", "PM10"].map(
                      (heading) => (
                        <th key={heading} className="px-5 py-3 font-semibold">
                          {heading}
                        </th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {history
                    .slice(-10)
                    .reverse()
                    .map((item) => (
                      <tr key={item.timestamp} className="hover:bg-slate-50">
                        <td className="px-5 py-3 font-medium">
                          {formatDate(item.timestamp)}
                        </td>
                        <td className="px-5 py-3">{item.temperature} degC</td>
                        <td className="px-5 py-3">{item.humidity} %</td>
                        <td className="px-5 py-3">{item.co2} ppm</td>
                        <td className="px-5 py-3">{item.pm25}</td>
                        <td className="px-5 py-3">{item.pm10}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}