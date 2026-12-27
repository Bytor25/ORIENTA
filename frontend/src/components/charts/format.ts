/** Fechas, números y texto para las gráficas (es-CO, America/Bogota). Sin importar ECharts. */
import { TIME_ZONE } from "@/components/charts/theme";

const formatters = new Map<string, Intl.DateTimeFormat>();

function dateFormatter(options: Intl.DateTimeFormatOptions): Intl.DateTimeFormat {
  const key = JSON.stringify(options);
  let found = formatters.get(key);
  if (!found) {
    found = new Intl.DateTimeFormat("es-CO", options);
    formatters.set(key, found);
  }
  return found;
}

const wallClock = new Intl.DateTimeFormat("en-US", {
  timeZone: TIME_ZONE,
  hourCycle: "h23",
  year: "numeric",
  month: "numeric",
  day: "numeric",
  hour: "numeric",
  minute: "numeric",
  second: "numeric",
});

/**
 * Lleva un instante a "hora de pared" de America/Bogota expresada como si fuera UTC.
 * ECharts coloca las marcas del eje de tiempo (días, horas) según la zona del navegador o UTC y no
 * permite elegir otra; con `useUTC: true` y estos valores, las marcas caen en la hora de Bogotá
 * aunque el navegador esté en otra zona. Para mostrar el texto se formatea con `formatWallClock`.
 */
export function toWallClock(ms: number): number {
  const part: Record<string, number> = {};
  for (const { type, value } of wallClock.formatToParts(ms)) part[type] = Number(value);
  const fraction = ms - Math.floor(ms / 1000) * 1000;
  return (
    Date.UTC(part.year, part.month - 1, part.day, part.hour, part.minute, part.second) + fraction
  );
}

export function formatWallClock(wall: number, options: Intl.DateTimeFormatOptions): string {
  return dateFormatter({ ...options, timeZone: "UTC" }).format(wall);
}

/** Cuánto detalle tiene el eje de tiempo: define cómo se escriben las etiquetas y el cursor. */
export type TimeGranularity = "clock" | "minute" | "hour" | "day";

const DATE_TIME: Intl.DateTimeFormatOptions = {
  day: "2-digit",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
};

export const TIME_FORMATS: Record<
  TimeGranularity,
  { axis: Intl.DateTimeFormatOptions; tooltip: Intl.DateTimeFormatOptions }
> = {
  clock: {
    axis: { hour: "2-digit", minute: "2-digit" },
    tooltip: { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" },
  },
  minute: {
    axis: { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" },
    tooltip: DATE_TIME,
  },
  hour: { axis: { day: "2-digit", month: "short", hour: "2-digit" }, tooltip: DATE_TIME },
  day: {
    axis: { day: "2-digit", month: "short", year: "2-digit" },
    tooltip: { day: "2-digit", month: "short", year: "numeric" },
  },
};

const numberFormat = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 2 });

export function formatNumber(value: number): string {
  return numberFormat.format(value);
}

export function withUnit(text: string, unit?: string | null): string {
  return unit ? `${text} ${unit}` : text;
}

/** Los nombres de estaciones y sensores los escribe un administrador: se escapan antes de ir al tooltip. */
export function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/** Lo que recibe la función `formatter` del tooltip por cada serie (solo los campos que se usan). */
export interface TooltipParam {
  marker?: string;
  seriesId?: string;
  seriesName?: string;
  name?: string;
  value?: unknown;
}

export function asList<T>(params: T | T[]): T[] {
  return Array.isArray(params) ? params : [params];
}
