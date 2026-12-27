"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { publicApi } from "@/api/services/public";
import { FileDown } from "lucide-react";
import { buttonStyles } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { SelectField } from "@/components/ui/form";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { formatDateTime, formatNumber } from "@/lib/utils";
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

  const download = (
    <Link
      href={`/downloads?${new URLSearchParams(
        Object.entries({ station: fixedStation ?? station, sensor, variable }).filter(([, v]) => v),
      ).toString()}`}
      className={buttonStyles("secondary", "w-full sm:w-auto")}
    >
      <FileDown size={20} aria-hidden="true" />
      Generar archivo de descarga
    </Link>
  );

  return (
    <Card className="p-4 md:p-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h2 className="text-xl font-bold leading-7 text-ink">Registros</h2>
        <div className="flex w-full flex-wrap items-end gap-3 lg:w-auto">
          <SelectField
            label="Mostrar"
            className="w-full sm:w-auto"
            value={limit}
            onChange={(e) => setLimit(Number(e.target.value))}
          >
            {LIMITS.map((n) => (
              <option key={n} value={n}>
                Últimos {n} registros
              </option>
            ))}
          </SelectField>
          {download}
        </div>
      </div>
      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {!fixedStation && (
          <SelectField
            label="Estación"
            value={station}
            onChange={(e) => setStation(e.target.value)}
          >
            <option value="">Todas</option>
            {stations.map((s) => (
              <option key={s.code} value={s.code}>
                {s.name}
              </option>
            ))}
          </SelectField>
        )}
        <SelectField
          label="Sensor"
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
        </SelectField>
        <SelectField
          label="Variable"
          value={variable}
          onChange={(e) => setVariable(e.target.value)}
        >
          <option value="">Todas</option>
          {variables.map(([key, name]) => (
            <option key={key} value={key}>
              {name}
            </option>
          ))}
        </SelectField>
      </div>

      <div className="mt-5">
        {error ? (
          <ErrorState message={error} />
        ) : !rows ? (
          <LoadingState label="Cargando registros…" />
        ) : rows.length === 0 ? (
          <EmptyState message="No hay registros para estos filtros" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-base leading-6 text-ink max-sm:text-sm max-sm:leading-5">
              <thead className="bg-canvas">
                <tr>
                  <th scope="col" className="border-b border-line px-3 py-2.5 font-bold">
                    Fecha y hora
                  </th>
                  {!fixedStation && (
                    <th
                      scope="col"
                      className="border-b border-line px-3 py-2.5 font-bold max-sm:hidden"
                    >
                      Estación
                    </th>
                  )}
                  <th
                    scope="col"
                    className="border-b border-line px-3 py-2.5 font-bold max-sm:hidden"
                  >
                    Sensor
                  </th>
                  <th scope="col" className="border-b border-line px-3 py-2.5 font-bold">
                    Variable
                  </th>
                  <th scope="col" className="border-b border-line px-3 py-2.5 text-right font-bold">
                    Valor
                  </th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={`${r.time}|${r.station_code}|${r.sensor}|${r.variable}`}>
                    <td className="border-b border-line px-3 py-3 align-top">
                      {formatDateTime(r.time)}
                      {!fixedStation && (
                        <span className="block text-sm text-ink-soft sm:hidden">
                          {r.station_name}
                        </span>
                      )}
                    </td>
                    {!fixedStation && (
                      <td className="border-b border-line px-3 py-3 max-sm:hidden">
                        {r.station_name}
                      </td>
                    )}
                    <td className="border-b border-line px-3 py-3 max-sm:hidden">{r.sensor}</td>
                    <td className="border-b border-line px-3 py-3 align-top">
                      {r.variable_name}
                      <span className="block text-sm text-ink-soft sm:hidden">{r.sensor}</span>
                    </td>
                    <td className="border-b border-line px-3 py-3 text-right align-top font-bold">
                      {formatNumber(r.value)} {r.unit}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Card>
  );
}
