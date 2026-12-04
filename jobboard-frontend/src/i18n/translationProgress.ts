import type { Job, ListingText, Translation } from "../api";

export type TranslationListing = Pick<Job, "source" | "company" | "title" | "description" | "visa_type" | "salary_text" | "translation"> & { id?: Job["id"] };
export type DisplayProgress = { listing: TranslationListing; language: string; translation: Translation };
const keys: ListingText[] = ["title", "salary_text", "visa_type", "description"];

function completed(translation: Translation, field: ListingText) {
  return translation.complete || (!!translation.missing && !translation.missing.includes(field));
}

/** Preserve complete fields across ordinary refreshes, never stale publisher wording.
 * A fresh complete result wins, and a new policy revision invalidates the old result.
 * Partial ranges are never spliced from two differently rendered descriptions. */
export function carryProgress(listing: TranslationListing | null, base: Translation | undefined,
                              previous: DisplayProgress | undefined, language: string) {
  if (!listing || !base || !previous || previous.language !== language ||
      !base.revision || base.revision !== previous.translation.revision ||
      listing.id == null || listing.id !== previous.listing.id || listing.source !== previous.listing.source ||
      listing.company !== previous.listing.company || listing.title !== previous.listing.title ||
      !base.missing?.length) return base;
  const fields = { ...base.fields };
  const missing = base.missing.filter(key => {
    if (!keys.includes(key) || !listing[key] || listing[key] !== previous.listing[key] ||
        !completed(previous.translation, key)) return true;
    if (previous.translation.fields[key] === undefined) delete fields[key];
    else fields[key] = previous.translation.fields[key];
    return false;
  });
  if (missing.length === base.missing.length) return base;
  return { ...base, fields, missing, complete: !missing.length, reviewed: false,
    original_description_ranges: missing.includes("description") ? base.original_description_ranges : undefined,
    qualification_subject_languages: missing.includes("description") ? base.qualification_subject_languages : undefined,
    original_title_range: missing.includes("title") ? base.original_title_range : undefined,
    original_title_qualifier_language: missing.includes("title") ? base.original_title_qualifier_language : undefined,
  };
}
