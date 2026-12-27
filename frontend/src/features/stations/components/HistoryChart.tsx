"use client";

import { useEffect, useMemo, useState } from "react";
import { publicApi } from "@/api/services/public";
import { TimeSeriesMultiChart, type TimeSeries } from "@/components/charts/TimeSeriesMultiChart";
import type { TimeGranularity } from "@/components/charts/format";
import { Card } from "@/components/ui/card";
import { ChoiceChip, SelectField } from "@/components/ui/form";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import type { CatalogSensor, PublicStation, RangeKey, SeriesResponse } from "@/types/public";

const RANGES: { key: RangeKey; label: string }[] = [
  { key: "24h", label: "Últimas 24 horas" },
  { key: "7d", label: "Semana" },
  { key: "30d", label: "Mes" },
  { key: "1y", label: "Año" },
  { key: "2y", label: "2 años" },
];
/** Detalle del eje de tiempo según el rango: 24 h por minuto, semana y mes por hora, año y 2 años por día. */
const GRANULARITY: Record<RangeKey, TimeGranularity> = {
  "24h": "minute",
  "7d": "hour",
  "30d": "hour",
  "1y": "day",
  "2y": "day",
};

interface ChartLine {
  id: string;
  name: string;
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

  // Los intervalos sin datos se cortan en la gráfica (no se interpola): ver TimeSeriesMultiChart.
  const chartSeries = useMemo<TimeSeries[]>(
    () =>
      (lines ?? []).map((line) => ({
        id: line.id,
        name: line.name,
        unit: line.response.unit,
        intervalMs: line.response.interval_seconds * 1000,
        points: line.response.series[0].points.map((p) => ({
          time: new Date(p.time).getTime(),
          value: p.average,
        })),
      })),
    [lines],
  );
  const hasData = chartSeries.some((series) => series.points.length > 0);

  if (!catalog.length) return <EmptyState message="Aún no hay sensores en el catálogo" />;

  const rangeSelect = (
    <SelectField label="Rango" value={range} onChange={(e) => setRange(e.target.value as RangeKey)}>
      {RANGES.map((item) => (
        <option key={item.key} value={item.key}>
          {item.label}
        </option>
      ))}
    </SelectField>
  );
  const sensorSelect = !comparing && (
    <SelectField
      label="Sensor"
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
    </SelectField>
  );
  const variableSelect = (
    <SelectField
      label="Variable"
      value={activeVariable?.key ?? ""}
      onChange={(e) => setVariableKey(e.target.value)}
    >
      {(comparing ? shared : variables).map((v) => (
        <option key={v.key} value={v.key}>
          {v.name} ({v.unit})
        </option>
      ))}
    </SelectField>
  );
  const compareToggle = canCompare && (
    <ChoiceChip
      type="checkbox"
      checked={compare}
      onChange={(e) => setCompare(e.target.checked)}
      className="self-end"
    >
      Comparar sensores
    </ChoiceChip>
  );

  const chart = error ? (
    <ErrorState message={error} />
  ) : !lines ? (
    <LoadingState label="Cargando gráfico…" />
  ) : !hasData ? (
    <EmptyState message="No hay datos para estos filtros" />
  ) : (
    <TimeSeriesMultiChart
      series={chartSeries}
      granularity={GRANULARITY[range]}
      yUnit={activeVariable?.unit}
      ariaLabel={`Histórico de ${activeVariable?.name ?? "la variable"}, ${
        RANGES.find((item) => item.key === range)?.label.toLowerCase() ?? range
      }`}
    />
  );

  // Detalle de una estación: filtros sueltos arriba y la gráfica en su tarjeta.
  if (fixedStation) {
    return (
      <div className="space-y-5">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {rangeSelect}
          {sensorSelect}
          {variableSelect}
          {compareToggle}
        </div>
        <Card className="p-4 md:p-6">
          <h2 className="mb-4 text-xl font-bold leading-7 text-ink">
            Histórico de {activeVariable?.name ?? "la variable"}
            {activeVariable ? ` (${activeVariable.unit})` : ""}
          </h2>
          {chart}
        </Card>
      </div>
    );
  }

  return (
    <Card className="p-4 md:p-6">
      <h2 className="text-2xl font-bold leading-8 text-ink">Datos de las estaciones</h2>
      <p className="mt-1 text-base leading-6 text-ink-soft">
        {picked.length ? "Estaciones elegidas." : "Promedio de todas las estaciones con datos."}
      </p>
      <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {rangeSelect}
        {sensorSelect}
        {variableSelect}
      </div>
      <fieldset className="mt-5">
        <legend className="mb-1.5 text-base font-bold leading-6 text-ink">
          Estaciones{" "}
          <span className="ml-1 text-sm font-normal text-ink-soft">
            {picked.length ? `${picked.length} elegidas` : "Se incluyen todas"}
          </span>
        </legend>
        <div className="flex flex-wrap gap-2">
          {stations.map((s) => (
            <ChoiceChip
              key={s.code}
              type="checkbox"
              checked={picked.includes(s.code)}
              onChange={(e) =>
                setPicked((list) =>
                  e.target.checked ? [...list, s.code] : list.filter((code) => code !== s.code),
                )
              }
            >
              {s.name}
            </ChoiceChip>
          ))}
        </div>
      </fieldset>
      <div className="mt-5 border-t border-line pt-5">{chart}</div>
    </Card>
  );
}
