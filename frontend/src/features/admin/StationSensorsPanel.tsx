"use client";

import { useCallback, useEffect, useState } from "react";
import { adminGet, adminSend, AdminApiError, type SensorInfo } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { Button } from "@/features/admin/ui";

/** Sensores de una estación ya creada: agregar y retirar (V-26). Sus lecturas se conservan. */
export function StationSensorsPanel({ stationId }: { stationId: number }) {
  const [assigned, setAssigned] = useState<SensorInfo[]>([]);
  const [catalog, setCatalog] = useState<SensorInfo[]>([]);
  const [pick, setPick] = useState<string[]>([]);
  const [msg, setMsg] = useState({ ok: true, text: "" });

  const load = useCallback(() => {
    adminGet<SensorInfo[]>(`/admin/stations/${stationId}/sensors`)
      .then(setAssigned)
      .catch(() => undefined);
    adminGet<SensorInfo[]>("/admin/sensors")
      .then(setCatalog)
      .catch(() => undefined);
  }, [stationId]);
  useEffect(load, [load]);

  async function run(action: () => Promise<unknown>, done: string) {
    try {
      await action();
      setMsg({ ok: true, text: done });
      setPick([]);
      load();
    } catch (e) {
      setMsg({
        ok: false,
        text:
          e instanceof AdminApiError
            ? (Object.values(e.fields)[0] ?? e.message)
            : "No fue posible completar la acción",
      });
    }
  }

  const have = new Set(assigned.map((s) => s.key));
  const available = catalog.filter((s) => s.active && !have.has(s.key));

  return (
    <Card className="max-w-2xl">
      <h2 className="text-lg font-bold">Sensores de la estación</h2>
      <ul className="mt-3 divide-y divide-slate-100">
        {assigned.map((s) => (
          <li key={s.key} className="flex items-center justify-between gap-3 py-2 text-sm">
            <span>
              {s.short_name}{" "}
              <span className="text-slate-400">({s.variables.map((v) => v.key).join(", ")})</span>
            </span>
            <button
              className="text-xs text-red-600 hover:underline"
              onClick={() =>
                run(
                  () => adminSend("DELETE", `/admin/stations/${stationId}/sensors/${s.key}`),
                  "Sensor retirado; sus lecturas se conservan",
                )
              }
            >
              Retirar
            </button>
          </li>
        ))}
      </ul>
      {available.length > 0 && (
        <div className="mt-4 border-t border-slate-100 pt-4">
          <p className="text-sm font-medium text-slate-700">Agregar sensores</p>
          <div className="mt-2 flex flex-wrap gap-4">
            {available.map((s) => (
              <label key={s.key} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={pick.includes(s.key)}
                  onChange={(e) =>
                    setPick(e.target.checked ? [...pick, s.key] : pick.filter((k) => k !== s.key))
                  }
                />
                {s.short_name}
              </label>
            ))}
          </div>
          <Button
            className="mt-3"
            disabled={pick.length === 0}
            onClick={() =>
              run(
                () => adminSend("POST", `/admin/stations/${stationId}/sensors`, { sensors: pick }),
                "Sensores agregados",
              )
            }
          >
            Agregar
          </Button>
        </div>
      )}
      {msg.text && (
        <p
          role={msg.ok ? "status" : "alert"}
          className={`mt-3 text-sm ${msg.ok ? "text-emerald-700" : "text-red-600"}`}
        >
          {msg.text}
        </p>
      )}
    </Card>
  );
}
