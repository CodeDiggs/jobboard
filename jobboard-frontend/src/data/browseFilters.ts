import type { Country } from "../api";

export const continents = {
  africa: "Africa", antarctica: "Antarctica", asia: "Asia", europe: "Europe",
  "north-america": "North America", oceania: "Oceania", "south-america": "South America",
} as const;
export const hemispheres = {
  north: "Northern Hemisphere", south: "Southern Hemisphere",
  east: "Eastern Hemisphere", west: "Western Hemisphere",
} as const;
export const visaOptions = {
  sponsored: "Visa sponsorship offered", "employee-card": "Employee Card (Czechia)", "blue-card": "EU Blue Card (Czechia)",
} as const;
// Permits that only one country issues. Its own page offers them; other countries' pages don't, because no job
// there can have them (Czech Labour Office data). The country directory keeps them to find that country.
const permitCountry: Partial<Record<keyof typeof visaOptions, string>> = { "employee-card": "CZ", "blue-card": "CZ" };
export function visaChoices(country?: string, selected?: string) {
  return (Object.keys(visaOptions) as (keyof typeof visaOptions)[]).filter(key =>
    !country || !permitCountry[key] || permitCountry[key] === country || key === selected);
}
export const housingOptions = { offered: "Housing offered" } as const;
export const benefitLabels = { ...visaOptions, "housing-offered": housingOptions.offered };
// Publisher limits on who may apply. USAJOBS "the public" means US citizens and nationals.
export const eligibilityLabels = {
  "us-citizens": "US citizens and nationals only",
  "us-federal-groups": "Only certain groups, such as US federal employees and veterans",
  // Both checked by the collectors against the publisher's own conditions.
  "eu-citizens": "EU citizens only", "dutch-nationals": "Dutch nationals only",
} as const;
export const supportLabels = { ...benefitLabels, ...eligibilityLabels };
export const isEligibilityFact = (fact: string): fact is keyof typeof eligibilityLabels => Object.hasOwn(eligibilityLabels, fact);
export type SupportFact = keyof typeof supportLabels;
export type BrowseFilters = { continent: string; hemisphere: string; visa: string; housing: string; q: string };
export const emptyFilters: BrowseFilters = { continent: "", hemisphere: "", visa: "", housing: "", q: "" };
export const MAX_SEARCH = 100;

export function readFilters(params: URLSearchParams): BrowseFilters {
  function option(key: keyof BrowseFilters, options: object) {
    const value = params.get(key) ?? "";
    return Object.hasOwn(options, value) ? value : "";
  }
  return { continent: option("continent", continents), hemisphere: option("hemisphere", hemispheres),
    visa: option("visa", visaOptions), housing: option("housing", housingOptions),
    q: (params.get("q") ?? "").replace(/\s+/g, " ").trim().slice(0, MAX_SEARCH) };
}

export function inGeography(country: Country, filters: BrowseFilters) {
  return (!filters.continent || country.continents?.includes(filters.continent)) &&
    (!filters.hemisphere || country.hemispheres?.includes(filters.hemisphere));
}

export function benefitQuery({ visa, housing }: BrowseFilters) {
  const params = new URLSearchParams();
  if (visa) params.set("visa", visa);
  if (housing) params.set("housing", housing);
  return params;
}

export function searchQuery({ q }: BrowseFilters) {
  return q ? new URLSearchParams({ q }) : new URLSearchParams();
}
