"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { publicApi } from "@/api/services/public";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { formatDate, formatNumber } from "@/lib/utils";
import type { CatalogSensor, PublicStation, ReadingRow } from "@/types/public";

const LIMITS = [10, 20, 50, 100];

/** Tabla de últimos registros (C-04), con filtros por estación, sensor y variable. */
export function ReadingsTable({
  stations,
  catalog,
  fixedStation,
}: {
  stations: PublicStation[];
  catalog: CatalogSensor[];
  fixedStation?: string;
}) {
  const [limit, setLimit] = useState(10);
  const [station, setStation] = useState(fixedStation ?? "");
  const [sensor, setSensor] = useState("");
  const [variable, setVariable] = useState("");
  const [result, setResult] = useState<{ key: string; rows?: ReadingRow[]; error?: string }>();
  const requestKey = JSON.stringify([limit, fixedStation ?? station, sensor, variable]);
  // El resultado vale solo para la petición que lo produjo: al cambiar un filtro se vuelve a cargar.
  const rows = result?.key === requestKey ? result.rows : undefined;
  const error = result?.key === requestKey ? (result.error ?? "") : "";

  const variables = useMemo(() => {
    const source = sensor ? catalog.filter((s) => s.key === sensor) : catalog;
    const seen = new Map<string, string>();
    source.forEach((s) => s.variables.forEach((v) => seen.set(v.key, v.name)));
    return [...seen.entries()];
  }, [catalog, sensor]);

  useEffect(() => {
    const controller = new AbortController();
    publicApi
      .readings({ limit, station: fixedStation ?? station, sensor, variable }, controller.signal)
      .then((rows) => setResult({ key: requestKey, rows }))
      .catch((e: Error) => {
        if (e.name !== "AbortError") setResult({ key: requestKey, error: e.message });
      });
    return () => controller.abort();
  }, [limit, station, sensor, variable, fixedStation, requestKey]);

  const select = "mt-1 block rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm";

  return (
    <Card className="overflow-hidden p-0">
      <div className="flex flex-wrap items-end gap-3 border-b border-slate-100 p-5">
        <h2 className="mr-auto font-bold">Últimos registros</h2>
        <Link
          href={`/downloads?${new URLSearchParams(
            Object.entries({ station: fixedStation ?? station, sensor, variable }).filter(
              ([, v]) => v,
            ),
          ).toString()}`}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
        >
          Generar archivo de descarga
        </Link>
        <label className="text-xs text-slate-500">
          Cantidad
          <select
            className={select}
            value={limit}
            onChange={(e) => setLimit(Number(e.target.value))}
          >
            {LIMITS.map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
        {!fixedStation && (
          <label className="text-xs text-slate-500">
            Estación
            <select className={select} value={station} onChange={(e) => setStation(e.target.value)}>
              <option value="">Todas</option>
              {stations.map((s) => (
                <option key={s.code} value={s.code}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
        )}
        <label className="text-xs text-slate-500">
          Sensor
          <select
            className={select}
            value={sensor}
            onChange={(e) => {
              setSensor(e.target.value);
              setVariable("");
            }}
          >
            <option value="">Todos</option>
            {catalog.map((s) => (
              <option key={s.key} value={s.key}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs text-slate-500">
          Variable
          <select className={select} value={variable} onChange={(e) => setVariable(e.target.value)}>
            <option value="">Todas</option>
            {variables.map(([key, name]) => (
              <option key={key} value={key}>
                {name}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error ? (
        <ErrorState message={error} />
      ) : !rows ? (
        <LoadingState label="Cargando registros…" />
      ) : rows.length === 0 ? (
        <EmptyState message="No hay registros para estos filtros" />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-400">
              <tr>
                {[
                  "Fecha (Colombia)",
                  ...(fixedStation ? [] : ["Estación"]),
                  "Sensor",
                  "Variable",
                  "Valor",
                ].map((h) => (
                  <th key={h} className="px-5 py-3 font-semibold">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r) => (
                <tr
                  key={`${r.time}|${r.station_code}|${r.sensor}|${r.variable}`}
                  className="hover:bg-slate-50"
                >
                  <td className="px-5 py-3 font-medium">{formatDate(r.time)}</td>
                  {!fixedStation && <td className="px-5 py-3">{r.station_name}</td>}
                  <td className="px-5 py-3">{r.sensor}</td>
                  <td className="px-5 py-3">{r.variable_name}</td>
                  <td className="px-5 py-3">
                    {formatNumber(r.value)} {r.unit}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
