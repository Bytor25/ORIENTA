"use client";

import { useEffect, useState } from "react";
import { CircleAlert, Info, Siren } from "lucide-react";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { formatDate } from "@/lib/utils";
import { alertsApi } from "@/api/services/alerts";
import type { Alert } from "@/types";

const config = {
  critical: {
    label: "Criticas",
    icon: Siren,
    styles: "bg-surface text-[#b91c1c] border-status-crit",
  },
  warning: {
    label: "Advertencias",
    icon: CircleAlert,
    styles: "bg-cream text-ink border-cream",
  },
  info: {
    label: "Informativas",
    icon: Info,
    styles: "bg-tint text-ink border-tint",
  },
};

export function AlertsClient() {
  const [alerts, setAlerts] = useState<Alert[]>();
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    alertsApi
      .list(controller.signal)
      .then(setAlerts)
      .catch((e: Error) => {
        if (e.name !== "AbortError") setError(e.message);
      });
    return () => controller.abort();
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!alerts) return <LoadingState />;
  if (!alerts.length) return <EmptyState message="No hay alertas activas. Todo se ve bien." />;

  return (
    <div className="grid gap-5 lg:grid-cols-3">
      {(["critical", "warning", "info"] as const).map((severity) => {
        const items = alerts.filter((alert) => alert.severity === severity);
        const { label, icon: Icon, styles } = config[severity];

        return (
          <section key={severity}>
            <div className={`mb-3 flex items-center gap-2 rounded-xl border px-4 py-3 ${styles}`}>
              <Icon size={18} />
              <h2 className="font-bold">{label}</h2>
              <span className="ml-auto text-sm">{items.length}</span>
            </div>

            <div className="space-y-3">
              {items.length ? (
                items.map((alert) => (
                  <Card key={alert.id} className="p-4">
                    <div className="flex items-start justify-between gap-3">
                      <span className="rounded-md bg-canvas px-2 py-1 text-[10px] font-bold uppercase text-ink-soft">
                        {alert.variable}
                      </span>
                      <time className="text-[11px] text-ink-soft">
                        {formatDate(alert.timestamp, true)}
                      </time>
                    </div>
                    <p className="mt-4 text-sm font-semibold">{alert.message}</p>
                    <p className="mt-2 text-xs text-ink-soft">
                      Estacion: {alert.station_id} · Valor: {alert.value}
                    </p>
                  </Card>
                ))
              ) : (
                <p className="py-6 text-center text-sm text-ink-soft">Sin alertas</p>
              )}
            </div>
          </section>
        );
      })}
    </div>
  );
}
