import { apiGet } from "@/api/http";
import type { Alert } from "@/types";

export const alertsApi = {
  list: (signal?: AbortSignal) => apiGet<Alert[]>("/alerts", signal),
};
