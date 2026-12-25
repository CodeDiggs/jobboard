import type { SupportFact } from "./data/browseFilters";

export type ListingText = "title" | "description" | "salary_text" | "visa_type";
export type Translation = {
  language: string;
  /** Changes whenever reviewed wording or the translation safety policy changes. */
  revision?: string | null;
  /** "excerpt": reviewed wording of a card excerpt, which on-device translation does not touch. */
  fields: Partial<Record<ListingText | "excerpt", string>>;
  missing?: ListingText[];
  complete: boolean;
  reviewed?: boolean;
  /** Half-open Unicode code-point offsets in the displayed description. */
  original_description_ranges?: [number, number][];
  /** Source languages of isolated qualification subjects, keyed by their original range start. */
  qualification_subject_languages?: Record<number, string>;
  original_title_range?: [number, number];
  /** Known language when the remaining title range describes an already translated occupation. */
  original_title_qualifier_language?: string;
};

export interface Job {
  translation?: Translation;
  support_facts?: SupportFact[];
  country_code?: string | null;
  id: number | string;
  title: string;
  country?: string | null;
  region?: string | null;
  visa_type?: string | null;
  salary?: number | null;
  salary_text?: string | null;
  currency?: string | null;
  description?: string | null;
  company?: string | null;
  source?: string | null;
  placement_plan?: string;
  application_method?: "direct" | "publisher" | "paused" | "unavailable";
  source_date?: string;
  source_name?: string;
  source_url?: string;
  terms_url?: string;
  credit?: string;
  locations?: { country: string; country_code?: string | null; region: string }[];
  apply_url?: string | null;
  /** Applying through iJobBoard needs a job seeker account with a résumé on file. */
  apply_gate?: "account_resume";
  residence_required?: boolean;
  /** The opening of the description without contact details, shown on cards. */
  excerpt?: string;
  /** Language of the original excerpt, when known, for the lang attribute. */
  excerpt_language?: string | null;
  /** Signed out, the full job needs an account; where job seeker signup is closed, the original posting is linked. */
  details_gate?: "account" | "signup_closed";
  original_url?: string | null;
}

export type Country = { name: string; code: string; count: number; aliases: string[];
  available_collection?: string | null;
  continents?: string[]; hemispheres?: string[];
  has_domestic_source: boolean; boards: { name: string; url: string; referral_only?: boolean }[] };
export type Region = { name: string; code: string };
export type RegionGroup = { name: string | null; regions: Region[] };

const apiBase = (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "");
export const tokenKey = "codediggs.jobboard.token";

export const listingEventsUrl = apiBase + "/api/listing-events";

export class ApiError extends Error {
  readonly status: number;
  readonly code?: string;
  constructor(message: string, status: number, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

// Opt in only for idempotent GET reads, never for payments or form submissions.
// A Render replacement with the attached disk leaves no instance for about 40-50 s
// (#177), so check after 5, 15, 30, 45, 60, 75 and 90 seconds.
export function gatewayReadDelay(error: unknown, retry: number): number | undefined {
  if (error instanceof ApiError && [502, 503, 504].includes(error.status)) {
    return [5000, 10000, 15000, 15000, 15000, 15000, 15000][retry];
  }
}

export async function apiResponse(path: string, options?: RequestInit): Promise<Response> {
  const response = await fetch(apiBase + path, { credentials: "include", ...options });
  if (response.status === 428) {
    location.assign("/agreement?" + new URLSearchParams({ next: location.pathname + location.search }));
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new ApiError(error?.message ?? error?.msg ?? "The service could not complete this request.", response.status, error?.code);
  }
  return response;
}

export async function apiRequest<T>(path: string, options?: RequestInit): Promise<T> {
  return (await apiResponse(path, options)).json() as Promise<T>;
}

export const getCountries = () => apiRequest<string[]>("/api/countries");
export const getDirectory = (query: string, signal: AbortSignal) =>
  apiRequest<Country[]>("/api/countries?view=directory" + (query ? "&" + query : ""), { signal, cache: "no-store" });

export const getRegions = (country: string) =>
  apiRequest<string[]>("/api/regions?" + new URLSearchParams({ country }));
export const getRegionGroups = (country: string, signal: AbortSignal) =>
  apiRequest<RegionGroup[]>("/api/regions?" + new URLSearchParams({ country, grouped: "1" }), { signal, cache: "no-store" });

type JobSource = "local" | "indeed" | "japanjobs" | "gaijinpot" | "all";
const jobPaths: Record<JobSource, string> = {
  local: "/api/jobs", indeed: "/api/indeed/jobs", japanjobs: "/api/japanjobs/jobs",
  gaijinpot: "/api/gaijinpot/jobs", all: "/api/aggregate/all",
};

export function getJobs(params: { source?: JobSource; country?: string; region?: string } = {}, signal?: AbortSignal) {
  const query = new URLSearchParams();
  if (params.country) query.set("country", params.country);
  if (params.region) query.set("region", params.region);
  const path = jobPaths[params.source ?? "local"];
  return apiRequest<Job[]>(query.size ? path + "?" + query : path, { signal, cache: "no-store" });
}

type JobPage = { jobs: Job[]; total: number; page: number; pages: number;
  remote_collection?: { total: number; checked: number; url: string };
  website_collection?: { name: string; total: number; url: string } };
export const getJobPage = (query: string, signal: AbortSignal) =>
  apiRequest<JobPage>("/api/jobs?" + query, { signal, cache: "no-store" });

// Where the jobs matching a search are: countries (code only) or, inside a country, its regions.
export type SearchPlace = { code: string; name?: string; count: number };
export const getSearchPlaces = (query: string, signal: AbortSignal) =>
  apiRequest<SearchPlace[]>("/api/jobs/places?" + query, { signal, cache: "no-store" });

export type BelgianPage = JobPage & { edition: string; credit: string; license: string; source_url: string };
export const getBelgianPage = (query: string, signal: AbortSignal) =>
  apiRequest<BelgianPage>("/api/collections/leforem?" + query, { signal, cache: "no-store" });
export const belgianDownload = apiBase + "/api/collections/leforem/download";

export async function getJobById(id: number | string, signal?: AbortSignal, language?: string, country?: string): Promise<Job | null> {
  try {
    const path = typeof id === "string" && /^forem-\d+$/.test(id)
      ? "/api/collections/leforem/" + id.slice(6) : "/api/jobs/" + encodeURIComponent(id);
    const params = new URLSearchParams();
    if (language) params.set("lang", language);
    if (country) params.set("country", country);
    // A signed-in applicant with a résumé receives gated application links.
    const token = sessionStorage.getItem(tokenKey);
    return await apiRequest<Job>(path + (params.size ? "?" + params : ""),
      { signal, cache: "no-store", headers: token ? { Authorization: "Bearer " + token } : undefined });
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

export async function getLocalizedJob(query: string, signal: AbortSignal) {
  const params = new URLSearchParams(query);
  const id = params.get("id") ?? "";
  const country = params.get("country") || undefined;
  const match = /^(forem-)?([1-9]\d{0,15})$/.exec(id);
  if (!match || !Number.isSafeInteger(Number(match[2]))) return null;
  if (match[1] && country && !/^(be|belgium)$/i.test(country)) return null;
  const job = await getJobById(id, signal, params.get("lang") ?? undefined, country);
  return job && String(job.id) === id ? job : null;
}
