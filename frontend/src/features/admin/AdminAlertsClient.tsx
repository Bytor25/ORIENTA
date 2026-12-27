"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { adminGet, adminSend, type AdminAlert, type AlertList } from "@/api/admin";
import { CircleAlert, Info, TriangleAlert, type LucideIcon } from "lucide-react";
import { Card } from "@/components/ui/card";
import { SelectField } from "@/components/ui/form";
import { StatusPill, type StatusTone } from "@/components/ui/status-pill";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { useAuth } from "@/features/admin/AuthProvider";
import { Button, PageHeader } from "@/features/admin/ui";
import { cn, formatDateTime } from "@/lib/utils";

export const stateTone: Record<string, { label: string; tone: StatusTone; icon: LucideIcon }> = {
  Critical: { label: "Crítica", tone: "crit", icon: CircleAlert },
  Warning: { label: "Advertencia", tone: "warn", icon: TriangleAlert },
  Informative: { label: "Informativa", tone: "info", icon: Info },
};

export function AlertBadge({ state }: { state: string }) {
  const tone = stateTone[state] ?? stateTone.Informative;
  return <StatusPill tone={tone.tone} icon={tone.icon} label={tone.label} />;
}

const PAGE = 20;

export function AdminAlertsClient() {
  const { refreshUnseen, unseen } = useAuth();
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

  const stationLabel = (a: AdminAlert) =>
    a.station &&
    (a.station.deleted ? (
      <Link href="/admin/stations/deleted" className="underline">
        {a.station.name} (eliminada)
      </Link>
    ) : (
      a.station.name
    ));

  return (
    <div className="space-y-6">
      <PageHeader title="Alertas" />
      <Card className="p-4 md:p-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="grid w-full gap-4 sm:w-auto sm:grid-cols-[repeat(2,minmax(0,220px))]">
            <SelectField
              label="Tipo"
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
            </SelectField>
            <SelectField
              label="Estado"
              value={seen}
              onChange={(e) => {
                setSeen(e.target.value);
                setOffset(0);
              }}
            >
              <option value="">Todas</option>
              <option value="false">No vistas</option>
              <option value="true">Vistas</option>
            </SelectField>
          </div>
          {data && (
            <p className="text-sm leading-5 text-ink-soft">
              {unseen} no {unseen === 1 ? "vista" : "vistas"} · {data.total}{" "}
              {data.total === 1 ? "alerta" : "alertas"}
            </p>
          )}
        </div>

        {error ? (
          <div className="mt-5">
            <ErrorState message={error} />
          </div>
        ) : !data ? (
          <div className="mt-5">
            <LoadingState />
          </div>
        ) : data.items.length === 0 ? (
          <div className="mt-5">
            <EmptyState
              title="No hay alertas con estos filtros"
              message="Cambia el tipo o el estado para ver otras."
            />
          </div>
        ) : (
          <>
            <ul className="mt-4 divide-y divide-line">
              {data.items.map((a) => (
                <li
                  key={a.id}
                  className="grid gap-3 py-4 md:grid-cols-[150px_minmax(0,1fr)_auto_auto] md:items-center md:gap-6"
                >
                  <div>
                    <AlertBadge state={a.state} />
                  </div>
                  <div className="min-w-0 space-y-0.5">
                    <p className="text-lg font-bold leading-6 text-ink">
                      <Link href={`/admin/alerts/${a.id}`} className="hover:underline">
                        {a.type}
                      </Link>
                      {a.station && <> · {stationLabel(a)}</>}
                    </p>
                    <p className="text-base leading-6 text-ink">{a.description}</p>
                    <p className="text-sm leading-5 text-ink-soft">
                      {formatDateTime(a.opened_at)}
                      {a.administrator &&
                        ` · Por: ${a.administrator.name ?? "Usuario no disponible"}`}
                      {a.state !== "Informative" &&
                        ` · ${a.closed_at ? `Cerrada ${formatDateTime(a.closed_at)}` : "Abierta"}`}
                    </p>
                  </div>
                  <p className="flex items-center gap-2 text-base leading-6 text-ink md:w-24">
                    <span
                      aria-hidden="true"
                      className={cn(
                        "size-2.5 shrink-0 rounded-full",
                        a.seen ? "border border-ink-soft" : "bg-brand-dark",
                      )}
                    />
                    <span className={cn(!a.seen && "font-bold")}>
                      {a.seen ? "Vista" : "No vista"}
                    </span>
                  </p>
                  <div className="md:w-[200px]">
                    <Button variant="secondary" className="w-full" onClick={() => toggle(a)}>
                      {a.seen ? "Marcar como no vista" : "Marcar como vista"}
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
            <div className="mt-2 flex flex-wrap items-center justify-between gap-3 text-base text-ink-soft">
              <span>
                {offset + 1}–{Math.min(offset + PAGE, data.total)} de {data.total}
              </span>
              <div className="flex gap-3">
                <Button
                  variant="secondary"
                  disabled={offset === 0}
                  onClick={() => setOffset(Math.max(0, offset - PAGE))}
                >
                  Anterior
                </Button>
                <Button
                  variant="secondary"
                  disabled={offset + PAGE >= data.total}
                  onClick={() => setOffset(offset + PAGE)}
                >
                  Siguiente
                </Button>
              </div>
            </div>
          </>
        )}
      </Card>
    </div>
  );
}
