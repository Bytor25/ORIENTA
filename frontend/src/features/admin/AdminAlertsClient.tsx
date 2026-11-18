"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { adminGet, adminSend, type AdminAlert, type AlertList } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { useAuth } from "@/features/admin/AuthProvider";
import { Button, PageHeader } from "@/features/admin/ui";
import { cn, formatDate } from "@/lib/utils";

export const stateTone: Record<string, { label: string; cls: string }> = {
  Critical: { label: "Crítica", cls: "bg-red-50 text-red-700 ring-red-600/20" },
  Warning: { label: "Advertencia", cls: "bg-amber-50 text-amber-700 ring-amber-600/20" },
  Informative: { label: "Informativa", cls: "bg-sky-50 text-sky-700 ring-sky-600/20" },
};

export function AlertBadge({ state }: { state: string }) {
  const tone = stateTone[state] ?? stateTone.Informative;
  return (
    <span
      className={cn("rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset", tone.cls)}
    >
      {tone.label}
    </span>
  );
}

const PAGE = 20;

export function AdminAlertsClient() {
  const { refreshUnseen } = useAuth();
  const [data, setData] = useState<AlertList>();
  const [error, setError] = useState("");
  const [state, setState] = useState("");
  const [seen, setSeen] = useState("");
  const [offset, setOffset] = useState(0);

  const load = useCallback(() => {
    const q = new URLSearchParams({ limit: String(PAGE), offset: String(offset) });
    if (state) q.append("state", state);
    if (seen) q.set("seen", seen);
    adminGet<AlertList>(`/admin/alerts?${q}`)
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, [state, seen, offset]);
  useEffect(load, [load]);

  async function toggle(alert: AdminAlert) {
    await adminSend("PUT", `/admin/alerts/${alert.id}/seen`, { seen: !alert.seen });
    load();
    refreshUnseen();
  }

  const select = "mt-1 block rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm";

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="ADMINISTRACIÓN" title="Alertas" />
      <div className="flex flex-wrap gap-3">
        <label className="text-xs text-slate-500">
          Tipo
          <select
            className={select}
            value={state}
            onChange={(e) => {
              setState(e.target.value);
              setOffset(0);
            }}
          >
            <option value="">Todas</option>
            <option value="Critical">Críticas</option>
            <option value="Warning">Advertencias</option>
            <option value="Informative">Informativas</option>
          </select>
        </label>
        <label className="text-xs text-slate-500">
          Estado
          <select
            className={select}
            value={seen}
            onChange={(e) => {
              setSeen(e.target.value);
              setOffset(0);
            }}
          >
            <option value="">Todas</option>
            <option value="false">Sin ver</option>
            <option value="true">Vistas</option>
          </select>
        </label>
      </div>

      {error ? (
        <ErrorState message={error} />
      ) : !data ? (
        <LoadingState />
      ) : data.items.length === 0 ? (
        <EmptyState message="No hay alertas con estos filtros" />
      ) : (
        <div className="space-y-3">
          {data.items.map((a) => (
            <Card key={a.id} className={cn("p-4", !a.seen && "border-l-4 border-l-leaf")}>
              <div className="flex flex-wrap items-center gap-3">
                <AlertBadge state={a.state} />
                <Link href={`/admin/alerts/${a.id}`} className="font-semibold hover:underline">
                  {a.type}
                </Link>
                {a.station && (
                  <span className="text-sm text-slate-500">
                    ·{" "}
                    {a.station.deleted ? (
                      <Link href="/admin/stations/deleted" className="underline">
                        {a.station.name} (eliminada)
                      </Link>
                    ) : (
                      a.station.name
                    )}
                  </span>
                )}
                <time className="ml-auto text-xs text-slate-400">{formatDate(a.opened_at)}</time>
              </div>
              <p className="mt-2 text-sm text-slate-600">{a.description}</p>
              <div className="mt-3 flex items-center gap-3 text-xs text-slate-400">
                {a.administrator && (
                  <span>Por: {a.administrator.name ?? "Usuario no disponible"}</span>
                )}
                {a.state !== "Informative" && (
                  <span>
                    {a.closed_at ? `Cerrada ${formatDate(a.closed_at, true)}` : "Abierta"}
                  </span>
                )}
                <Button
                  variant="ghost"
                  className="ml-auto px-3 py-1 text-xs"
                  onClick={() => toggle(a)}
                >
                  {a.seen ? "Marcar como no vista" : "Marcar como vista"}
                </Button>
              </div>
            </Card>
          ))}
          <div className="flex items-center justify-between text-sm text-slate-500">
            <span>
              {offset + 1}–{Math.min(offset + PAGE, data.total)} de {data.total}
            </span>
            <div className="flex gap-2">
              <Button
                variant="ghost"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE))}
              >
                Anterior
              </Button>
              <Button
                variant="ghost"
                disabled={offset + PAGE >= data.total}
                onClick={() => setOffset(offset + PAGE)}
              >
                Siguiente
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
