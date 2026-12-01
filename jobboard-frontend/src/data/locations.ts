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
  return value.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/[^\p{L}\p{N}]/gu, "");
}

export function filterCountries(countries: Country[], input: string, withListings = false, language = "en") {
  const query = searchKey(input);
  const candidates = withListings ? countries.filter(c => c.count > 0) : countries;
  const collator = new Intl.Collator(language, { sensitivity: "base" });
  const sorted = [...candidates].sort((a, b) => collator.compare(countryName(a.name, a.code, language), countryName(b.name, b.code, language)));
  if (!query) return sorted;
  const exact = sorted.find(c => c.aliases.some(alias => searchKey(alias) === query));
  if (query.length <= 3 && exact) return [exact];
  return sorted.filter(c => [countryName(c.name, c.code, language), c.code, c.name, ...c.aliases].some(alias => searchKey(alias).includes(query)));
}

export function readBrowseLocation() {
  const params = new URLSearchParams(window.location.search);
  const page = Number(params.get("page"));
  const collectionPage = Number(params.get("collection_page"));
  return { filters: readFilters(params), collectionPage: Number.isSafeInteger(collectionPage) && collectionPage > 0 ? collectionPage : 1, view: params.get("view"), country: params.get("country"), region: params.get("region"),
    page: Number.isSafeInteger(page) && page > 0 ? page : 1 };
}

export function browseHref(country: string | null, region: string | null = null, page = 1, collectionPage = 1, filters?: BrowseFilters) {
  const url = new URL(window.location.href);
  for (const key of ["country", "region", "page", "collection_page", "view", "checkout", "plan"]) url.searchParams.delete(key);
  if (filters) {
    for (const [key, value] of Object.entries(filters)) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
  }
  if (country) {
    url.searchParams.set("country", country);
    if (region) url.searchParams.set("region", region);
    if (collectionPage > 1) url.searchParams.set("collection_page", String(collectionPage));
    if (page > 1) url.searchParams.set("page", String(page));
  }
  return url.pathname + url.search;
}
