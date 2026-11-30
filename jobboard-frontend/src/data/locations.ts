import type { Country } from "../api";

const regionNames = new Intl.DisplayNames(["en"], { type: "region", fallback: "none" });
const collator = new Intl.Collator("en", { sensitivity: "base" });

export function countryName(name: string, code?: string) {
  return (code && regionNames.of(code)) || (name === "USA" ? "United States" : name);
}

export function countryFlag(code: string) {
  return Array.from(code, char => String.fromCodePoint(127397 + char.charCodeAt(0))).join("");
}

function searchKey(value: string) {
  return value.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/[^\p{L}\p{N}]/gu, "");
}

export function filterCountries(countries: Country[], input: string, withListings = false) {
  const query = searchKey(input);
  const candidates = withListings ? countries.filter(c => c.count > 0) : countries;
  const sorted = [...candidates].sort((a, b) => collator.compare(countryName(a.name, a.code), countryName(b.name, b.code)));
  if (!query) return sorted;
  const exact = sorted.find(c => c.aliases.some(alias => searchKey(alias) === query));
  if (query.length <= 3 && exact) return [exact];
  return sorted.filter(c => [countryName(c.name, c.code), ...c.aliases].some(alias => searchKey(alias).includes(query)));
}

export function readBrowseLocation() {
  const params = new URLSearchParams(window.location.search);
  const page = Number(params.get("page"));
  const collectionPage = Number(params.get("collection_page"));
  return { collectionPage: Number.isSafeInteger(collectionPage) && collectionPage > 0 ? collectionPage : 1, view: params.get("view"), country: params.get("country"), region: params.get("region"),
    page: Number.isSafeInteger(page) && page > 0 ? page : 1 };
}

export function browseHref(country: string | null, region: string | null = null, page = 1, collectionPage = 1) {
  const url = new URL(window.location.href);
  for (const key of ["country", "region", "page", "collection_page", "view", "checkout", "plan"]) url.searchParams.delete(key);
  if (country) {
    url.searchParams.set("country", country);
    if (region) url.searchParams.set("region", region);
    if (collectionPage > 1) url.searchParams.set("collection_page", String(collectionPage));
    if (page > 1) url.searchParams.set("page", String(page));
  }
  return url.pathname + url.search;
}
