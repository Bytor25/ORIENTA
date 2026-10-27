import { toApiError } from "@/api/errors";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  process.env.VITE_API_BASE_URL ??
  "http://localhost:8000/api/v1";

export async function apiGet<T>(
  path: string,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    signal,
    credentials: "include",
    headers: { Accept: "application/json" },
    cache: "no-store",
  });

  if (!response.ok) {
    throw await toApiError(response);
  }

  return response.json() as Promise<T>;
}