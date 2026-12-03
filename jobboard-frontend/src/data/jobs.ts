import type { Job } from "../api";
import { countryName } from "./locations";

export function jobPay(job: Job, language = "en") {
  if (job.salary_text) return job.salary_text;
  if (job.salary == null) return null;
  return [job.salary.toLocaleString(language), job.currency].filter(Boolean).join(" ");
}

export function jobLocation(job: Job, language = "en") {
  const country = job.country ? countryName(job.country, job.country_code, language) : "";
  const region = job.region || "";
  if (!country) return region;
  // A publisher may include the English country name in a comma-delimited
  // workplace string. Localize that exact component instead of suppressing
  // the localized country; retain the rest of the publisher's place names.
  const match = (value: string) => value.trim().normalize("NFC").toLowerCase();
  const countryNames = new Set([country, job.country ?? "", countryName(job.country ?? "", job.country_code, "en")].map(match));
  let included = false;
  const parts = region.split(",").map(part => {
    if (!part.trim() || !countryNames.has(match(part))) return part.trim();
    included = true;
    return country;
  }).filter(Boolean);
  if (!included) parts.push(country);
  return parts.join(", ");
}
