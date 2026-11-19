"use client";

import Link from "next/link";
import { useState } from "react";
import { Eye, EyeOff, MapPin, Pencil } from "lucide-react";
import { adminSend, AdminApiError } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { SensorBadge } from "@/components/status/StationBadge";
import { Button } from "@/features/admin/ui";
import type { PublicStation } from "@/types/public";

/** Una estación oculta tal como la ve el administrador en el listado (HU-3.2.1): lleva el `id` para sus botones. */
export type HiddenStation = PublicStation & { id: number };

/** Tarjeta con el indicador *Oculta* y los botones de gestión; el público nunca la ve (RN-39). */
export function HiddenStationCard({
  station,
  onChanged,
}: {
  station: HiddenStation;
  onChanged: () => void;
}) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function show() {
    setBusy(true);
    setError("");
    try {
      await adminSend("POST", `/admin/stations/${station.id}/show`);
      onChanged();
    } catch (e) {
      setError(e instanceof AdminApiError ? e.message : "No fue posible mostrar la estación");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="border-dashed bg-slate-50/60">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-leaf">
            {station.code}
          </p>
          <h2 className="mt-1 text-lg font-bold">{station.name}</h2>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700">
          <EyeOff size={13} />
          Oculta
        </span>
      </div>

      <p className="mt-4 flex items-center gap-2 text-sm text-slate-500">
        <MapPin size={16} className="shrink-0" />
        {station.address ?? "Sin dirección registrada"}
      </p>

      <ul className="mt-4 space-y-1.5">
        {station.sensors.map((sensor) => (
          <li key={sensor.key} className="flex items-center justify-between gap-2 text-sm">
            <span className="text-slate-600">{sensor.name}</span>
            <SensorBadge state={sensor.state} />
          </li>
        ))}
      </ul>

      <p className="mt-4 text-xs text-slate-500">Solo la ven los administradores.</p>
      <div className="mt-3 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
        <Link href={`/admin/stations/${station.id}`}>
          <Button variant="ghost" aria-label={`Editar ${station.name}`}>
            <Pencil size={14} className="mr-1 inline" />
            Editar
          </Button>
        </Link>
        <Button variant="ghost" disabled={busy} onClick={show}>
          <Eye size={14} className="mr-1 inline" />
          Mostrar
        </Button>
      </div>
      {error && (
        <p role="alert" className="mt-2 text-sm text-red-600">
          {error}
        </p>
      )}
    </Card>
  );
}
