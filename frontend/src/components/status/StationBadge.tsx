import { Check, ChartNoAxesColumn, Minus, Pause, TriangleAlert, X } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { StatusInline, StatusPill, type StatusTone } from "@/components/ui/status-pill";
import { sensorStateLabels, stationStateLabels, stationTone } from "@/lib/status";
import type { AlertLevel, PublicStation, SensorState, StationState } from "@/types/public";

const stateStyle: Record<StationState, { tone: StatusTone; icon: LucideIcon }> = {
  NoData: { tone: "nodata", icon: Minus },
  Active: { tone: "ok", icon: Check },
  Warning: { tone: "warn", icon: TriangleAlert },
  Error: { tone: "crit", icon: X },
  Inactive: { tone: "inactive", icon: Pause },
};

/** Estado de la estación: activa, con advertencia, sin datos, inactiva… (el nivel de alerta va aparte). */
export function StationBadge({ state }: { state: StationState; level?: AlertLevel }) {
  const { tone, icon } = stateStyle[state];
  return <StatusPill tone={tone} icon={icon} label={stationStateLabels[state]} />;
}

const sensorTone: Record<SensorState, { tone: StatusTone; icon: LucideIcon }> = {
  Ok: { tone: "ok", icon: Check },
  Warning: { tone: "warn", icon: TriangleAlert },
  Offline: { tone: "off", icon: Pause },
};

export function SensorBadge({ state }: { state: SensorState }) {
  const { tone, icon } = sensorTone[state];
  return <StatusInline tone={tone} icon={icon} label={sensorStateLabels[state]} />;
}

/** Nivel de alerta más alto entre las variables de la estación, con su color e ícono. */
export function StationLevel({ station }: { station: PublicStation }) {
  const { kind } = stationTone(station.state, station.alert_level);
  if (kind === "nodata" || kind === "inactive") {
    return <StatusInline tone="nodata" icon={Minus} label="Sin datos de las variables" large />;
  }
  const names = (level: "Critical" | "Warning") =>
    station.alerts
      .filter((a) => a.level === level)
      .map((a) => a.variable)
      .join(", ");
  if (station.alert_level === "Critical") {
    return (
      <StatusInline
        tone="crit"
        icon={ChartNoAxesColumn}
        label={`Nivel crítico por ${names("Critical")}`}
        large
      />
    );
  }
  if (station.alert_level === "Warning") {
    return (
      <StatusInline
        tone="warn"
        icon={ChartNoAxesColumn}
        label={`Nivel de advertencia por ${names("Warning")}`}
        large
      />
    );
  }
  return (
    <StatusInline
      tone="ok"
      icon={ChartNoAxesColumn}
      label="Nivel normal en todas las variables"
      large
    />
  );
}
