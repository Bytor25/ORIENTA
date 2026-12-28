import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

const TIME_ZONE = "America/Bogota"; // UTC-5, formato uniforme (RF-G06)

export function formatDate(value: string | null | undefined, compact = false) {
  if (!value) return "Sin datos";
  return new Intl.DateTimeFormat("es-CO", {
    timeZone: TIME_ZONE,
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    ...(compact ? {} : { year: "numeric" }),
  }).format(new Date(value));
}

export function formatNumber(value: number) {
  return new Intl.NumberFormat("es-CO", { maximumFractionDigits: 2 }).format(value);
}

/** Fecha y hora cortas en hora de Colombia: 20/12/2026, 10:00. */
export function formatDateTime(value: string | null | undefined) {
  if (!value) return "Sin datos";
  return new Intl.DateTimeFormat("es-CO", {
    timeZone: TIME_ZONE,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(new Date(value));
}
