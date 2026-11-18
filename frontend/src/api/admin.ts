// Cliente de la API de administración. Usa la cookie de sesión (HttpOnly) y envía
// X-Requested-With en las acciones que cambian datos (protección contra CSRF).

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export class AdminApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public fields: Record<string, string> = {},
  ) {
    super(message);
  }
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      signal,
      credentials: "include",
      cache: "no-store",
      headers: {
        Accept: "application/json",
        ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(method !== "GET" ? { "X-Requested-With": "uco-web" } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    if ((e as Error).name === "AbortError") throw e;
    throw new AdminApiError("No hay conexión con el servidor", 0);
  }
  if (response.status === 204) return undefined as T;
  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    const fields = (data?.errors?.fields ?? {}) as Record<string, string>;
    const detail = Array.isArray(data?.detail) ? "Hay datos no válidos" : data?.detail;
    throw new AdminApiError(
      detail ?? "No fue posible completar la acción",
      response.status,
      fields,
    );
  }
  return data as T;
}

export const adminGet = <T>(path: string, signal?: AbortSignal) =>
  request<T>("GET", path, undefined, signal);
export const adminSend = <T>(
  method: "POST" | "PUT" | "PATCH" | "DELETE",
  path: string,
  body?: unknown,
) => request<T>(method, path, body ?? {});

// -- tipos ------------------------------------------------------------------------------------

export interface Admin {
  name: string;
  email: string;
  role?: string;
}

export type AdminStationState =
  "NoData" | "Active" | "Warning" | "Error" | "Inactive" | "Hidden" | "Deleted";

export interface AdminStation {
  id: number;
  code: string;
  name: string;
  description: string | null;
  address: string | null;
  latitude: number | null;
  longitude: number | null;
  state: AdminStationState;
  alert_level: string;
  action_label: "Deshabilitar" | "Habilitar" | "Mostrar" | null;
  version: number;
  sensors: string[];
  created_at: string | null;
  last_message_at: string | null;
}

export interface Credentials {
  username: string;
  password: string;
  topic: string;
  broker_synced: boolean;
}
export interface CreatedStation {
  station: AdminStation;
  credentials: Credentials;
}

export interface DeletedStation {
  id: number;
  code: string;
  name: string;
  address: string | null;
  deleted_at: string | null;
  deleted_by: { id: string; name: string | null } | null;
  reason: string | null;
}

export interface Place {
  latitude: number;
  longitude: number;
  address: string;
}

export interface AdminAlert {
  id: number;
  type: string;
  state: "Warning" | "Critical" | "Informative";
  station: { id: number; code: string; name: string; deleted: boolean } | null;
  sensor: string | null;
  variable: string | null;
  administrator: { id: string; name: string | null } | null;
  opened_at: string;
  closed_at: string | null;
  description: string;
  seen: boolean;
}

export interface VariableInfo {
  key: string;
  name: string;
  symbol: string;
  unit: string;
  minimum: number | null;
  maximum: number | null;
}
export interface SensorInfo {
  key: string;
  short_name: string;
  manufacturer: string | null;
  model: string;
  datasheet_url: string | null;
  active: boolean;
  variables: VariableInfo[];
  station_count: number;
}

export interface FormatInfo {
  id: number;
  name: string;
  description: string | null;
  version: number;
  definition: Record<string, unknown>;
  stations: string[];
  created_at: string;
}
export interface FormatVersion {
  number: number;
  valid_from: string;
  created_by: string | null;
  active: boolean;
  definition: Record<string, unknown>;
}
export interface FormatTestResult {
  valid_definition: boolean;
  definition_errors: Record<string, string>;
  sample_error: string | null;
  station: { value: string | null; found: boolean; matches_station: boolean | null } | null;
  timestamp: {
    raw: string | null;
    readable: boolean;
    instant: string | null;
    contract_format: boolean;
    within_tolerance_of_now: boolean;
  } | null;
  recognized: { sensor: string; variable: string; value: number }[];
  missing: { sensor: string; variable: string; path: string }[];
  problems: string[];
  unassigned: unknown[];
}

export interface AlertList {
  items: AdminAlert[];
  total: number;
  limit: number;
  offset: number;
}
export interface AlertDetail extends AdminAlert {
  evidence_table: Record<string, unknown>[] | null;
  extra: Record<string, unknown> | null;
}

export type DownloadState = "Validating" | "Generating" | "Generated" | "Error" | "Canceled";
export interface DownloadJob {
  id: string;
  state: DownloadState;
  progress: number;
  format: "csv" | "json";
  can_cancel: boolean;
  size_bytes: number | null;
  filename: string | null;
  expires_at: string | null;
  expired: boolean;
  error: string | null;
}
export interface DownloadConfig {
  captcha_provider: string | null;
  captcha_site_key: string | null;
  max_range_days: number;
  max_rows: number;
  retention_hours: number;
}
