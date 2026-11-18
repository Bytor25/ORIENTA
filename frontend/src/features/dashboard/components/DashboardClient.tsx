"use client";

import dynamic from "next/dynamic";
import { Activity, RadioTower, TriangleAlert, WifiOff } from "lucide-react";
import { publicApi } from "@/api/services/public";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { IndicativeNotice, StaleNotice } from "@/components/ui/IndicativeNotice";
import { StationCard } from "@/features/stations/components/StationCard";
import { stationTone } from "@/lib/status";
import { useAutoRefresh } from "@/lib/useAutoRefresh";

// Leaflet necesita el navegador: no se renderiza en el servidor.
const StationMap = dynamic(() => import("@/features/map/components/StationMap"), {
  ssr: false,
  loading: () => <LoadingState label="Cargando mapa…" />,
});

const LEGEND = [
  { label: "Sin alerta", color: "#10b981" },
  { label: "Advertencia", color: "#f59e0b" },
  { label: "Crítica", color: "#dc2626" },
  { label: "Sin datos o sin conexión", color: "#94a3b8" },
];

export function DashboardClient() {
  const {
    data: stations,
    error,
    stale,
    hasData,
  } = useAutoRefresh((signal) => publicApi.stations(signal));

  if (!hasData && error) return <ErrorState message={error} />;
  if (!stations) return <LoadingState label="Sincronizando estaciones…" />;

  const muted = stations.filter((s) => stationTone(s.state, s.alert_level).muted).length;
  const inAlert = stations.filter(
    (s) => !stationTone(s.state, s.alert_level).muted && s.alert_level !== "Ninguno",
  );
  const counts = [
    {
      label: "Estaciones",
      value: stations.length,
      icon: RadioTower,
      color: "text-slate-700 bg-slate-100",
    },
    {
      label: "Sin alerta",
      value: stations.length - muted - inAlert.length,
      icon: Activity,
      color: "text-emerald-700 bg-emerald-100",
    },
    {
      label: "En alerta",
      value: inAlert.length,
      icon: TriangleAlert,
      color: "text-amber-700 bg-amber-100",
    },
    {
      label: "Sin datos o sin conexión",
      value: muted,
      icon: WifiOff,
      color: "text-slate-600 bg-slate-100",
    },
  ];

  return (
    <div className="space-y-6">
      <section>
        <p className="text-sm font-semibold text-leaf">CALIDAD DEL AIRE · RIONEGRO</p>
        <h1 className="mt-1 text-3xl font-bold tracking-tight sm:text-4xl">Mapa de estaciones</h1>
        <p className="mt-2 max-w-2xl text-slate-500">
          Cada punto es una estación; su color indica el nivel de alerta de sus variables.
        </p>
      </section>

      <StaleNotice show={stale} />

      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {counts.map(({ label, value, icon: Icon, color }) => (
          <Card key={label} className="flex items-center gap-4 p-4">
            <span className={`grid h-10 w-10 place-items-center rounded-xl ${color}`}>
              <Icon size={19} />
            </span>
            <div>
              <strong className="block text-2xl">{value}</strong>
              <span className="text-xs text-slate-500">{label}</span>
            </div>
          </Card>
        ))}
      </section>

      {stations.length === 0 ? (
        <EmptyState message="Aún no hay estaciones registradas" />
      ) : (
        <>
          <StationMap stations={stations} />
          <ul
            className="flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-600"
            aria-label="Leyenda del mapa"
          >
            {LEGEND.map((item) => (
              <li key={item.label} className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-full" style={{ background: item.color }} />
                {item.label}
              </li>
            ))}
          </ul>
        </>
      )}

      <IndicativeNotice />

      {inAlert.length > 0 && (
        <section className="space-y-3">
          <h2 className="font-bold">Estaciones en alerta</h2>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {inAlert.map((station) => (
              <StationCard key={station.code} station={station} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
