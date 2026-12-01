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
  const parts = region.toLowerCase().split(",").map(part => part.trim());
  const includesCountry = parts.includes(country.toLowerCase()) || parts.includes((job.country ?? "").toLowerCase());
  return country && !includesCountry
    ? [region, country].filter(Boolean).join(", ") : region || country;
}
