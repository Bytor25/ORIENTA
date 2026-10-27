import { apiGet } from "@/api/http";
import type { Measurement, TimeRange } from "@/types";

export const measurementsApi = {
  latest: (stationId: string, signal?: AbortSignal) =>
    apiGet<Measurement>(
      `/stations/${encodeURIComponent(stationId)}/latest`,
      signal,
    ),
  history: (stationId: string, range: TimeRange, signal?: AbortSignal) =>
    apiGet<Measurement[]>(
      `/stations/${encodeURIComponent(stationId)}/measurements?range=${range}`,
      signal,
    ),
};