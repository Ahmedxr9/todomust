import { request } from "./api";

/**
 * Bridge used by the orval-generated TanStack Query hooks so they share the
 * same token-refresh and error handling as the hand-written client.
 */
export async function orvalRequest<T>(url: string, options: RequestInit = {}): Promise<T> {
  const method = (options.method ?? "GET").toUpperCase();
  const path = url.replace(/^\/api\/v1/, "");
  const body =
    typeof options.body === "string" && options.body.length > 0
      ? JSON.parse(options.body)
      : undefined;

  return request<T>(path, { method, body, auth: true });
}
