"use client";

import { useCallback, useEffect, useState } from "react";
import { adminGet, adminSend, AdminApiError, type SensorInfo } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { ChoiceChip } from "@/components/ui/form";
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
    <Card id="sensores" className="max-w-3xl scroll-mt-6 p-4 md:p-6">
      <h2 className="text-xl font-bold leading-7 text-ink">Sensores de la estación</h2>
      <ul className="mt-3 divide-y divide-line">
        {assigned.map((s) => (
          <li key={s.key} className="flex items-center justify-between gap-3 py-2 text-base">
            <span>
              {s.short_name}{" "}
              <span className="text-ink-soft">({s.variables.map((v) => v.key).join(", ")})</span>
            </span>
            <button
              className="min-h-11 text-base text-[#b91c1c] underline"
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
        <div className="mt-4 border-t border-line pt-4">
          <p className="mb-2 text-base font-bold leading-6 text-ink">Agregar sensores</p>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {available.map((s) => (
              <ChoiceChip
                key={s.key}
                type="checkbox"
                checked={pick.includes(s.key)}
                onChange={(e) =>
                  setPick(e.target.checked ? [...pick, s.key] : pick.filter((k) => k !== s.key))
                }
              >
                {s.short_name}
              </ChoiceChip>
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
          className={`mt-3 text-base ${msg.ok ? "text-ink" : "text-[#b91c1c]"}`}
        >
          {msg.text}
        </p>
      )}
    </Card>
  );
}
