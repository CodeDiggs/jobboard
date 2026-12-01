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
export const housingOptions = { offered: "Housing offered" } as const;
export const supportLabels = { ...visaOptions, "housing-offered": housingOptions.offered };
export type SupportFact = keyof typeof supportLabels;
export type BrowseFilters = { continent: string; hemisphere: string; visa: string; housing: string };
export const emptyFilters: BrowseFilters = { continent: "", hemisphere: "", visa: "", housing: "" };

export function readFilters(params: URLSearchParams): BrowseFilters {
  function option(key: keyof BrowseFilters, options: object) {
    const value = params.get(key) ?? "";
    return Object.hasOwn(options, value) ? value : "";
  }
  return { continent: option("continent", continents), hemisphere: option("hemisphere", hemispheres),
    visa: option("visa", visaOptions), housing: option("housing", housingOptions) };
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
