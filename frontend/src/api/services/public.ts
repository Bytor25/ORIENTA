import { apiGet } from "@/api/http";
import type {
  CatalogSensor,
  PublicStation,
  RangeKey,
  ReadingRow,
  SeriesResponse,
} from "@/types/public";

function query(params: Record<string, string | number | string[] | undefined>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === "") continue;
    if (Array.isArray(value)) value.forEach((v) => search.append(key, v));
    else search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

export const publicApi = {
  stations: (signal?: AbortSignal) =>
    apiGet<PublicStation[]>("/public/stations", signal),
  station: (code: string, signal?: AbortSignal) =>
    apiGet<PublicStation>(`/public/stations/${encodeURIComponent(code)}`, signal),
  catalog: (signal?: AbortSignal) =>
    apiGet<CatalogSensor[]>("/public/catalog", signal),
  refreshSeconds: (signal?: AbortSignal) =>
    apiGet<{ update_interval_seconds: number }>("/config/refresh", signal),
  series: (
    args: { sensor: string; variable: string; range: RangeKey; stations?: string[] },
    signal?: AbortSignal,
  ) =>
    apiGet<SeriesResponse>(
      `/public/series${query({
        sensor: args.sensor,
        variable: args.variable,
        range: args.range,
        station: args.stations,
      })}`,
      signal,
    ),
  readings: (
    args: { limit: number; station?: string; sensor?: string; variable?: string },
    signal?: AbortSignal,
  ) => apiGet<ReadingRow[]>(`/public/readings${query(args)}`, signal),
};
