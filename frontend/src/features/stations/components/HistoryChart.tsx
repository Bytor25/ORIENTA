"use client";

import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { publicApi } from "@/api/services/public";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { cn } from "@/lib/utils";
import type { CatalogSensor, PublicStation, RangeKey, SeriesResponse } from "@/types/public";

const RANGES: { key: RangeKey; label: string }[] = [
  { key: "24h", label: "24 horas" },
  { key: "7d", label: "Semana" },
  { key: "30d", label: "Mes" },
  { key: "1y", label: "Año" },
  { key: "2y", label: "2 años" },
];
const COLORS = [
  "#128267",
  "#4d8ed9",
  "#e08a1e",
  "#8e5bd9",
  "#d9534f",
  "#2fa5a5",
  "#7a8b2e",
  "#b0527d",
];

const TIME_ZONE = "America/Bogota";

function label(ms: number, rangeKey: RangeKey) {
  const long = rangeKey === "1y" || rangeKey === "2y";
  return new Intl.DateTimeFormat("es-CO", {
    timeZone: TIME_ZONE,
    day: "2-digit",
    month: "short",
    ...(rangeKey === "24h"
      ? { hour: "2-digit", minute: "2-digit" }
      : long
        ? { year: "2-digit" }
        : { hour: "2-digit" }),
  }).format(new Date(ms));
}

interface ChartLine {
  id: string;
  name: string;
  color: string;
  response: SeriesResponse;
  station: string;
}

/**
 * Gráfico histórico (C-03). Con `fixedStation` es el del detalle: una estación y, en modo
 * comparación, varios sensores con la misma variable. Sin ella es el del listado: varias estaciones.
 */
export function HistoryChart({
  stations,
  catalog,
  fixedStation,
}: {
  stations: PublicStation[];
  catalog: CatalogSensor[];
  fixedStation?: string;
}) {
  const stationSensors = useMemo(() => {
    if (!fixedStation) return catalog;
    const own = new Set(stations.find((s) => s.code === fixedStation)?.sensors.map((s) => s.key));
    return catalog.filter((s) => own.has(s.key));
  }, [catalog, stations, fixedStation]);

  const [compare, setCompare] = useState(false);
  const [sensorKey, setSensorKey] = useState("");
  const [variableKey, setVariableKey] = useState("");
  const [range, setRange] = useState<RangeKey>("24h");
  const [picked, setPicked] = useState<string[]>([]);
  const [result, setResult] = useState<{ key: string; lines?: ChartLine[]; error?: string }>();

  const sensor = stationSensors.find((s) => s.key === sensorKey) ?? stationSensors[0];
  const variables = sensor?.variables ?? [];
  // Por defecto PM2.5 si el sensor lo mide: es la variable principal de calidad del aire.
  const variable =
    variables.find((v) => v.key === variableKey) ??
    variables.find((v) => v.key === "pm25") ??
    variables[0];

  // Variables que más de un sensor de la estación mide: las únicas comparables.
  const shared = useMemo(() => {
    const count = new Map<string, number>();
    stationSensors.forEach((s) =>
      s.variables.forEach((v) => count.set(v.key, (count.get(v.key) ?? 0) + 1)),
    );
    const seen = new Map<string, CatalogSensor["variables"][number]>();
    stationSensors.forEach((s) =>
      s.variables.forEach((v) => {
        if ((count.get(v.key) ?? 0) > 1) seen.set(v.key, v);
      }),
    );
    return [...seen.values()];
  }, [stationSensors]);
  const compareVariable =
    shared.find((v) => v.key === variableKey) ?? shared.find((v) => v.key === "pm25") ?? shared[0];
  const canCompare = Boolean(fixedStation) && shared.length > 0;
  const comparing = compare && canCompare;
  const activeVariable = comparing ? compareVariable : variable;

  const codes = fixedStation ? [fixedStation] : picked.length ? picked : undefined;
  const requestKey = JSON.stringify([sensor?.key, activeVariable?.key, range, comparing, codes]);
  // El resultado vale solo para la petición que lo produjo: al cambiar un filtro se vuelve a cargar.
  const lines = result?.key === requestKey ? result.lines : undefined;
  const error = result?.key === requestKey ? (result.error ?? "") : "";

  useEffect(() => {
    if (!activeVariable || !sensor) return;
    const controller = new AbortController();
    const sensorsToLoad = comparing
      ? stationSensors.filter((s) => s.variables.some((v) => v.key === activeVariable.key))
      : [sensor];
    Promise.all(
      sensorsToLoad.map((s) =>
        publicApi.series(
          { sensor: s.key, variable: activeVariable.key, range, stations: codes },
          controller.signal,
        ),
      ),
    )
      .then((responses) => {
        const result: ChartLine[] = [];
        responses.forEach((response, i) =>
          response.series.forEach((series) => {
            const name = comparing ? sensorsToLoad[i].name : series.station_name;
            result.push({
              id: `${sensorsToLoad[i].key}|${series.station_code}`,
              name,
              color: COLORS[result.length % COLORS.length],
              response: { ...response, series: [series] },
              station: series.station_code,
            });
          }),
        );
        setResult({ key: requestKey, lines: result });
      })
      .catch((e: Error) => {
        if (e.name !== "AbortError") setResult({ key: requestKey, error: e.message });
      });
    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestKey]);

  // Una fila por instante; los intervalos sin datos quedan en null y se ven como hueco (no se interpola).
  const data = useMemo(() => {
    const byTime = new Map<number, Record<string, number | null>>();
    const put = (t: number, id: string, value: number | null) =>
      byTime.set(t, { ...(byTime.get(t) ?? {}), [id]: value });
    lines?.forEach((line) => {
      const step = line.response.interval_seconds * 1000;
      let previous: number | undefined;
      line.response.series[0].points.forEach((p) => {
        const t = new Date(p.time).getTime();
        // Si falta más de un intervalo, se inserta un vacío para que la línea se corte.
        if (previous !== undefined && t - previous > step * 1.5)
          put(previous + step, line.id, null);
        put(t, line.id, p.average);
        previous = t;
      });
    });
    return [...byTime.entries()].sort((a, b) => a[0] - b[0]).map(([t, v]) => ({ t, ...v }));
  }, [lines]);

  if (!catalog.length) return <EmptyState message="Aún no hay sensores en el catálogo" />;

  return (
    <Card>
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <h2 className="mr-auto font-bold">Histórico</h2>

        {canCompare && (
          <label className="flex items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={compare}
              onChange={(e) => setCompare(e.target.checked)}
            />
            Comparar sensores
          </label>
        )}

        {!comparing && (
          <label className="text-xs text-slate-500">
            Sensor
            <select
              className="mt-1 block rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm"
              value={sensor?.key ?? ""}
              onChange={(e) => {
                setSensorKey(e.target.value);
                setVariableKey("");
              }}
            >
              {stationSensors.map((s) => (
                <option key={s.key} value={s.key}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
        )}

        <label className="text-xs text-slate-500">
          Variable
          <select
            className="mt-1 block rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm"
            value={activeVariable?.key ?? ""}
            onChange={(e) => setVariableKey(e.target.value)}
          >
            {(comparing ? shared : variables).map((v) => (
              <option key={v.key} value={v.key}>
                {v.name} ({v.unit})
              </option>
            ))}
          </select>
        </label>

        {!fixedStation && (
          <label className="text-xs text-slate-500">
            Estaciones
            <select
              multiple
              size={Math.min(4, Math.max(2, stations.length))}
              className="mt-1 block rounded-lg border border-slate-200 bg-white px-2 py-1 text-sm"
              value={picked}
              onChange={(e) => setPicked([...e.target.selectedOptions].map((o) => o.value))}
              aria-describedby="stations-hint"
            >
              {stations.map((s) => (
                <option key={s.code} value={s.code}>
                  {s.name}
                </option>
              ))}
            </select>
            <span id="stations-hint" className="block text-[10px]">
              Sin selección: todas
            </span>
          </label>
        )}
      </div>

      <div className="mb-4 flex w-fit flex-wrap rounded-xl bg-slate-100 p-1">
        {RANGES.map((item) => (
          <button
            key={item.key}
            onClick={() => setRange(item.key)}
            className={cn(
              "rounded-lg px-3 py-1.5 text-xs font-semibold transition",
              range === item.key ? "bg-ink text-white" : "text-slate-500 hover:text-ink",
            )}
          >
            {item.label}
          </button>
        ))}
      </div>

      {error ? (
        <ErrorState message={error} />
      ) : !lines ? (
        <LoadingState label="Cargando gráfico…" />
      ) : data.length === 0 ? (
        <EmptyState message="No hay datos para estos filtros" />
      ) : (
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
              <CartesianGrid stroke="#e8efec" strokeDasharray="4 4" vertical={false} />
              <XAxis
                dataKey="t"
                type="number"
                scale="time"
                domain={["dataMin", "dataMax"]}
                tickFormatter={(t: number) => label(t, range)}
                tick={{ fontSize: 11, fill: "#70817c" }}
                minTickGap={40}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tick={{ fontSize: 11, fill: "#70817c" }}
                axisLine={false}
                tickLine={false}
                unit={activeVariable ? ` ${activeVariable.unit}` : ""}
                width={70}
              />
              <Tooltip
                labelFormatter={(t) => label(Number(t), range)}
                contentStyle={{ borderRadius: 12, border: "1px solid #e5ece9" }}
              />
              <Legend wrapperStyle={{ fontSize: 12, paddingTop: 12 }} />
              {lines.map((line) => (
                <Line
                  key={line.id}
                  dataKey={line.id}
                  name={line.name}
                  stroke={line.color}
                  strokeWidth={2.2}
                  dot={data.length <= 80 ? { r: 3 } : false} // con pocos puntos se marcan: uno aislado no dibuja línea
                  connectNulls={false}
                  type="linear"
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  );
}
