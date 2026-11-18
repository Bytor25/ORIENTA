import type { AlertLevel, SensorState, StationState } from "@/types/public";

// El estado siempre se muestra con texto además del color (RNF-02, HU-3.1.2).

export const stationStateLabels: Record<StationState, string> = {
  NoData: "Sin datos",
  Active: "Activa",
  Warning: "Con advertencia",
  Error: "Con error",
  Inactive: "Sin conexión",
};

export const sensorStateLabels: Record<SensorState, string> = {
  Ok: "Funcionando",
  Warning: "Con advertencia",
  Offline: "Sin conexión",
};

export const alertLevelLabels: Record<AlertLevel, string> = {
  Ninguno: "Sin alerta",
  Warning: "Advertencia",
  Critical: "Crítica",
};

export interface Tone {
  label: string;
  /** Color del marcador del mapa. */
  marker: string;
  /** Clases de la etiqueta. */
  badge: string;
  dot: string;
  /** Gris y opaca: sin datos o desconectada. */
  muted: boolean;
}

/** Color de una estación: gris si no hay datos o está desconectada; si no, el nivel más alto. */
export function stationTone(state: StationState, level: AlertLevel): Tone {
  if (state === "NoData" || state === "Inactive") {
    return {
      label: stationStateLabels[state],
      marker: "#94a3b8",
      badge: "bg-slate-100 text-slate-600 ring-slate-500/20",
      dot: "bg-slate-400",
      muted: true,
    };
  }
  if (level === "Critical") {
    return {
      label: alertLevelLabels.Critical,
      marker: "#dc2626",
      badge: "bg-red-50 text-red-700 ring-red-600/20",
      dot: "bg-red-500",
      muted: false,
    };
  }
  if (level === "Warning") {
    return {
      label: alertLevelLabels.Warning,
      marker: "#f59e0b",
      badge: "bg-amber-50 text-amber-700 ring-amber-600/20",
      dot: "bg-amber-500",
      muted: false,
    };
  }
  return {
    label: state === "Error" ? stationStateLabels.Error : alertLevelLabels.Ninguno,
    marker: "#10b981",
    badge: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
    dot: "bg-emerald-500",
    muted: false,
  };
}

export const INDICATIVE_NOTICE =
  "Los datos provienen de sensores de bajo costo y son indicativos: no reemplazan mediciones oficiales.";
