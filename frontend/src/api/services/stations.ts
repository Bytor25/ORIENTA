import { apiGet } from "@/api/http";
import type { DashboardSummary, Station } from "@/types";

export const stationsApi = {
  list: (signal?: AbortSignal) => apiGet<Station[]>("/stations", signal),
  get: (id: string, signal?: AbortSignal) =>
    apiGet<Station>(`/stations/${encodeURIComponent(id)}`, signal),
  summary: (signal?: AbortSignal) =>
    apiGet<DashboardSummary>("/dashboard/summary", signal),
};