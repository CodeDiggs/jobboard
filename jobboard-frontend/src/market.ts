import { apiRequest, apiResponse, ApiError, tokenKey } from "./api";

export { tokenKey };
export const expiredEvent = "jobboard-session-expired";
export type Plan = { id: string; name: string; days: number; amount: number; currency: string; description: string };
export type Offer = { plans: Plan[]; public_preview?: boolean; checkout_ready: boolean; checkout_mode: "test" | "live" | null; billing_portal_ready: boolean; checkout_held_countries?: string[] };
export type Placement = { id: string; plan: string; title: string; company: string; amount: number; days: number;
  description: string; region: string; salary_text: string; url: string | null;
  checkout_hold?: string | null; checkout_attempt: number | null; draft_version?: string | null; has_payment_document: boolean;
  status: string; job_id: number | null; country: string | null; starts_at?: number | null; ends_at: number | null; applications?: number | null };
export type Banner = { id: string; title: string; company: string; text: string; url: string | null; job_id: number | null; ends_at: number };
export type Resume = { version: string; filename: string; updated_at: number };
export type Application = { id: string; job_id: number; title: string; company: string; filename: string; created_at: number };
export type Handoff = { job_id: number; title: string; company: string | null; source: string; expires_at: number | null; opened_at: number };
export type Candidate = { id: string; name: string; email: string; filename: string; created_at: number };

export const getOffers = (_key: string, signal: AbortSignal) => apiRequest<Offer>("/api/plans", { signal });
export const money = (cents: number, language = "en") => new Intl.NumberFormat(language,
  { style: "currency", currency: "USD", currencyDisplay: "code", minimumFractionDigits: cents % 100 ? 2 : 0 }).format(cents / 100);
export const date = (seconds: number, language = "en") => new Date(seconds * 1000).toLocaleDateString(language);
export const errorText = (value: unknown) => value instanceof Error ? value.message : "Please try again.";

async function authorized(path: string, method: string, data?: unknown, options: Pick<RequestInit, "signal" | "headers"> = {}) {
  const token = sessionStorage.getItem(tokenKey);
  const headers = new Headers(options.headers);
  headers.set("Authorization", "Bearer " + (token ?? ""));
  let body: BodyInit | undefined;
  if (data instanceof FormData) body = data;
  else if (data !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(data);
  }
  try {
    return await apiResponse("/api" + path, { method, headers, body, signal: options.signal, cache: "no-store" });
  } catch (error) {
    if (error instanceof ApiError && [401, 422].includes(error.status) && sessionStorage.getItem(tokenKey) === token) {
      sessionStorage.removeItem(tokenKey);
      window.dispatchEvent(new Event(expiredEvent));
    }
    throw error;
  }
}

export async function privateRequest<T>(path: string, method = "GET", data?: unknown,
  { signal, ifMatch }: { signal?: AbortSignal; ifMatch?: string | null } = {}): Promise<T> {
  const headers = ifMatch ? { "If-Match": `"${ifMatch}"` } : undefined;
  return (await authorized(path, method, data, { signal, headers })).json() as Promise<T>;
}

export const getResume = (_key: string, signal: AbortSignal) =>
  privateRequest<{ resume: Resume | null }>("/me/resume", "GET", undefined, { signal });
export const getApplications = (_key: string, signal: AbortSignal) =>
  privateRequest<Application[]>("/me/applications", "GET", undefined, { signal });
export const getHandoffs = (_key: string, signal: AbortSignal) =>
  privateRequest<Handoff[]>("/me/handoffs", "GET", undefined, { signal });
export const getPlacements = (_key: string, signal: AbortSignal) =>
  privateRequest<Placement[]>("/placements", "GET", undefined, { signal });
export const getCandidates = (id: string, signal: AbortSignal) =>
  privateRequest<Candidate[]>("/placements/" + id + "/applications", "GET", undefined, { signal });

export async function downloadPdf(path: string, filename: string, version?: string) {
  const headers = version ? { "If-Match": `"${version}"` } : undefined;
  const response = await authorized(path, "GET", undefined, { headers });
  const url = URL.createObjectURL(await response.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
