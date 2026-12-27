"use client";

import dynamic from "next/dynamic";
import { useState } from "react";
import { ChartNoAxesColumn, Minus } from "lucide-react";
import { publicApi } from "@/api/services/public";
import { StatusInline, type StatusTone } from "@/components/ui/status-pill";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { StaleNotice } from "@/components/ui/IndicativeNotice";
import { useAutoRefresh } from "@/lib/useAutoRefresh";
import type { LucideIcon } from "lucide-react";

// Leaflet necesita el navegador: no se renderiza en el servidor.
const StationMap = dynamic(() => import("@/features/map/components/StationMap"), {
  ssr: false,
  loading: () => <LoadingState label="Cargando mapa…" />,
});

const LEGEND: { label: string; tone: StatusTone; icon: LucideIcon }[] = [
  { label: "Normal", tone: "ok", icon: ChartNoAxesColumn },
  { label: "Advertencia", tone: "warn", icon: ChartNoAxesColumn },
  { label: "Crítico", tone: "crit", icon: ChartNoAxesColumn },
  { label: "Sin datos", tone: "nodata", icon: Minus },
];

function Legend({ className }: { className?: string }) {
  return (
    <div className={className}>
      <h2 className="text-base font-bold leading-6 text-ink">¿Qué significan los colores?</h2>
      <ul className="mt-2 flex flex-wrap gap-x-5 gap-y-2 md:mt-0" aria-label="Leyenda del mapa">
        {LEGEND.map((item) => (
          <li key={item.label} className="text-base">
            <StatusInline tone={item.tone} icon={item.icon} label={item.label} large />
          </li>
        ))}
      </ul>
      <p className="mt-2 w-full text-sm leading-5 text-ink-soft md:mt-0">
        Muestran el nivel más alto entre las variables de cada estación, no el estado de la
        estación.
      </p>
    </div>
  );
}

export function DashboardClient() {
  const [popupOpen, setPopupOpen] = useState(false);
  const {
    data: stations,
    error,
    stale,
    hasData,
  } = useAutoRefresh((signal) => publicApi.stations(signal));

  if (!hasData && error) return <ErrorState message={error} />;
  if (!stations) return <LoadingState label="Sincronizando estaciones…" />;
  if (stations.length === 0) return <EmptyState message="Aún no hay estaciones registradas" />;

  return (
    <div className="space-y-4">
      <StaleNotice show={stale} />
      <div className="relative max-md:-mx-4 max-md:-mb-6 sm:max-md:-mx-6">
        <StationMap
          stations={stations}
          onPopupChange={setPopupOpen}
          className="h-[calc(100dvh-15rem)] min-h-[420px] max-md:border-x-0 md:h-[min(730px,calc(100dvh-14rem))] md:rounded-xl"
        />
        {/* En celular la leyenda flota sobre el mapa. */}
        {!popupOpen && (
          <Legend className="absolute inset-x-3 bottom-3 z-[500] rounded-xl bg-surface p-3 shadow-[0_2px_12px_rgba(0,0,0,0.25)] md:hidden" />
        )}
      </div>
      <Legend className="hidden flex-wrap items-center gap-x-6 gap-y-2 md:flex md:[&>p]:basis-full" />
    </div>
  );
}
