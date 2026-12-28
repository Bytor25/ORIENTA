import type { AlertLevel, SensorState, StationState } from "@/types/public";

// El estado siempre se muestra con texto además del color (RNF-02, HU-3.1.2).

export const stationStateLabels: Record<StationState, string> = {
  NoData: "Sin datos",
  Active: "Activa",
  Warning: "Advertencia",
  Error: "Con error",
  Inactive: "Inactiva",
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

export type ToneKind = "nodata" | "inactive" | "critical" | "warning" | "error" | "normal";

export interface Tone {
  label: string;
  /** Qué ícono y color lleva la etiqueta. */
  kind: ToneKind;
  /** Color del marcador del mapa. */
  marker: string;
  /** Gris y opaca: sin datos o desconectada. */
  muted: boolean;
}

/** Color de una estación: gris si no hay datos o está desconectada; si no, el nivel más alto. */
export function stationTone(state: StationState, level: AlertLevel): Tone {
  if (state === "NoData" || state === "Inactive") {
    return {
      label: stationStateLabels[state],
      kind: state === "NoData" ? "nodata" : "inactive",
      marker: "#8b939a",
      muted: true,
    };
  }
  if (level === "Critical") {
    return {
      label: alertLevelLabels.Critical,
      kind: "critical",
      marker: "#dc2626",
      muted: false,
    };
  }
  if (level === "Warning") {
    return {
      label: alertLevelLabels.Warning,
      kind: "warning",
      marker: "#d97706",
      muted: false,
    };
  }
  return {
    label: state === "Error" ? stationStateLabels.Error : alertLevelLabels.Ninguno,
    kind: state === "Error" ? "error" : "normal",
    marker: "#10b981",
    muted: false,
  };
}

export const INDICATIVE_NOTICE =
  "Los datos provienen de sensores de bajo costo y son indicativos: no reemplazan mediciones oficiales.";
