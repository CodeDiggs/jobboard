import { readFilters, type BrowseFilters } from "./browseFilters";
import type { Country } from "../api";

const names = new Map<string, Intl.DisplayNames>();
export function countryName(name: string, code?: string | null, language = "en") {
  const iso = code || (/^[A-Z]{2}$/.test(name) ? name : undefined);
  if (iso) {
    let regions = names.get(language);
    if (!regions) {
      regions = new Intl.DisplayNames(language, { type: "region", fallback: "none" });
      names.set(language, regions);
    }
    return regions.of(iso) || name;
  }
  return name === "USA" ? "United States" : name;
}

export function countryFlag(code: string) {
  return Array.from(code, char => String.fromCodePoint(127397 + char.charCodeAt(0))).join("");
}

function searchKey(value: string) {
  return value.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/g, "d").replace(/[^\p{L}\p{N}]/gu, "");
}

const vietnameseCountryNames: Record<string, string[]> = {
  US: ["Mỹ", "Hoa Kì", "Hoa Kỳ"], GB: ["Anh", "Anh Quốc"], AU: ["Úc", "Ô-xtrây-li-a"],
  NZ: ["Tân Tây Lan"], CZ: ["Cộng hòa Séc"], KR: ["Hàn Quốc", "Đại Hàn Dân Quốc"],
};

export function filterCountries(countries: Country[], input: string, language = "en") {
  const query = searchKey(input);
  const collator = new Intl.Collator(language, { sensitivity: "base" });
  const sorted = [...countries].sort((a, b) => collator.compare(countryName(a.name, a.code, language), countryName(b.name, b.code, language)));
  if (!query) return sorted;
  const localNames = (c: Country) => [countryName(c.name, c.code, language), ...(language === "vi" ? vietnameseCountryNames[c.code] ?? [] : [])];
  const allNames = (c: Country) => [...localNames(c), c.code, c.name, ...c.aliases];
  if (query.length <= 3) {
    const typed = input.trim().normalize("NFC");
    const iso = sorted.find(c => c.code === typed);
    if (iso) return [iso];
    const named = sorted.filter(c => localNames(c).some(name => name.toLowerCase() === typed.toLowerCase()));
    if (named.length) return named;
    const exact = sorted.filter(c => allNames(c).some(name => searchKey(name) === query));
    if (exact.length) return exact;
  }
  return sorted.filter(c => allNames(c).some(name => searchKey(name).includes(query)));
}

function readAreas(params: URLSearchParams) {
  if (!params.get("region")) return [];
  const county = params.get("area2") ?? "", town = params.get("area3") ?? "";
  return town ? [county, town] : county ? [county] : [];
}

export function readBrowseLocation() {
  const params = new URLSearchParams(window.location.search);
  const page = Number(params.get("page"));
  const collectionPage = Number(params.get("collection_page"));
  const jobs = params.getAll("job");
  const job = jobs.length > 1 ? "" : jobs[0] ?? null;
  return { job, filters: readFilters(params), collectionPage: Number.isSafeInteger(collectionPage) && collectionPage > 0 ? collectionPage : 1, view: params.get("view"), country: params.get("country"), region: params.get("region"),
    // Places below the region, as far as the country has levels (US: county, then town). A town can come
    // without a county ("" first) when its source names none.
    areas: readAreas(params),
    page: Number.isSafeInteger(page) && page > 0 ? page : 1 };
}

export function browseHref(country: string | null, region: string | null = null, page = 1, collectionPage = 1, filters?: BrowseFilters, areas: string[] = []) {
  const url = new URL(window.location.href);
  for (const key of ["country", "region", "area2", "area3", "page", "collection_page", "job", "view", "checkout", "plan"]) url.searchParams.delete(key);
  if (filters) {
    for (const [key, value] of Object.entries(filters)) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
  }
  if (country) {
    url.searchParams.set("country", country);
    if (region) {
      url.searchParams.set("region", region);
      areas.slice(0, 2).forEach((area, i) => { if (area) url.searchParams.set(`area${i + 2}`, area); });
    }
    if (collectionPage > 1) url.searchParams.set("collection_page", String(collectionPage));
    if (page > 1) url.searchParams.set("page", String(page));
  }
  return url.pathname + url.search;
}
