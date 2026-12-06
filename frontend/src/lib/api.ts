// Typed fetch layer over the FastAPI backend. Base is the relative "/api" prefix so the
// same code works in dev (Vite proxies /api → :8001) and behind a single origin in prod.
const BASE = "/api";

export class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(status: number, body: unknown) {
    super(`request failed with ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

// Clerk session token getter, registered by <AuthTokenBridge/> inside ClerkProvider.
let tokenGetter: (() => Promise<string | null>) | null = null;
export function setTokenGetter(fn: (() => Promise<string | null>) | null) {
  tokenGetter = fn;
}

type JsonBody = unknown;

// Demo sessions (lib/demo.ts) take precedence over Clerk so a mentor demo never touches a real account.
async function authHeaders(): Promise<Record<string, string>> {
  const demo = (() => { try { return JSON.parse(localStorage.getItem("fg_demo") ?? "null") as { token: string } | null; } catch { return null; } })();
  if (demo) return { Authorization: `Demo ${demo.token}` };
  const token = tokenGetter ? await tokenGetter() : null;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

/** POST and read a server-sent-event stream; calls onEvent for each `data:` JSON payload. */
export async function apiStream(path: string, body: JsonBody, onEvent: (e: Record<string, unknown>) => void): Promise<void> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST", headers: { "Content-Type": "application/json", ...(await authHeaders()) }, body: JSON.stringify(body),
  });
  if (!res.ok || !res.body) throw new ApiError(res.status, await res.json().catch(() => null));
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? "";
    for (const e of events) if (e.startsWith("data: ")) onEvent(JSON.parse(e.slice(6)) as Record<string, unknown>);
  }
}

async function request<T>(method: string, path: string, body?: JsonBody): Promise<T> {
  const headers: Record<string, string> = await authHeaders();
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (!res.ok) {
    const errBody = await res.json().catch(() => null);
    throw new ApiError(res.status, errBody);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

/** Human-readable message from an ApiError (FastAPI detail string or 422 list). */
export function errorMessage(err: unknown): string {
  if (err instanceof ApiError) {
    const b = err.body as { detail?: unknown } | null;
    if (typeof b?.detail === "string") return b.detail;
    if (Array.isArray(b?.detail)) {
      return b.detail
        .map((d: { msg?: string; loc?: unknown[] }) => {
          const field = Array.isArray(d.loc) ? d.loc[d.loc.length - 1] : "";
          return `${field ? `${String(field)}: ` : ""}${(d.msg ?? "").replace(/^Value error, /, "")}`;
        })
        .join("; ");
    }
    return `Request failed (${err.status})`;
  }
  return err instanceof Error ? err.message : "Something went wrong";
}

export const apiGet = <T>(path: string) => request<T>("GET", path);
export const apiPost = <T>(path: string, body?: JsonBody) => request<T>("POST", path, body ?? null);
export const apiPut = <T>(path: string, body?: JsonBody) => request<T>("PUT", path, body ?? null);
export const apiPatch = <T>(path: string, body?: JsonBody) =>
  request<T>("PATCH", path, body ?? null);
export const apiDelete = <T>(path: string) => request<T>("DELETE", path);
