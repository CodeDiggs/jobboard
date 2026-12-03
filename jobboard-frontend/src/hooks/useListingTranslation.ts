import { useEffect, useRef, useState } from "react";
import type { Job, ListingText, Translation } from "../api";
import { deviceText, hasDeviceTranslation } from "../i18n/deviceTranslation";

type Listing = Pick<Job, "title" | "description" | "visa_type" | "salary_text" | "translation">;
type Result = { listing: Listing; language: string; translation: Translation };

export function useListingTranslation(listing: Listing | null, language: string) {
  const element = useRef<HTMLElement>(null);
  const [local, setLocal] = useState<Result>();
  const server = listing?.translation?.language === language ? listing.translation : undefined;
  useEffect(() => {
    const hasSourceHint = !!(server?.qualification_subject_languages || server?.original_title_qualifier_language);
    if (!listing || !server?.missing?.length || !hasDeviceTranslation(hasSourceHint)) return;
    const source = listing, base = server;
    let active = true;
    async function run() {
      const fields = { ...base.fields };
      const missing: ListingText[] = [];
      for (const key of base.missing ?? []) {
        if (!active) return;
        const ranges = key === "description" ? base.original_description_ranges
          : key === "title" && base.original_title_range ? [base.original_title_range] : undefined;
        if (ranges?.length) {
          const displayed = Array.from(fields[key] ?? source[key] ?? "");
          let end = 0, value = "", complete = true;
          for (const [start, stop] of ranges) {
            if (!active) return;
            if (!Number.isInteger(start) || !Number.isInteger(stop) || start < end || stop <= start || stop > displayed.length) {
              complete = false;
              break;
            }
            const passage = displayed.slice(start, stop).join("");
            const sourceHint = key === "title" ? base.original_title_qualifier_language
              : base.qualification_subject_languages?.[start];
            const replacement = await deviceText(passage, language, sourceHint);
            value += displayed.slice(end, start).join("") + (replacement ?? passage);
            if (replacement === undefined) complete = false;
            end = stop;
          }
          value += displayed.slice(end).join("");
          if (value !== source[key]) fields[key] = value;
          else delete fields[key];
          if (!complete) missing.push(key);
          continue;
        }
        // Older responses can contain reviewed text without spelling out the original passages.
        if (base.fields[key] !== undefined) { missing.push(key); continue; }
        const text = source[key];
        if (!text) continue;
        const value = await deviceText(text, language, undefined, key === "salary_text");
        if (value === undefined) missing.push(key);
        else if (value !== text) fields[key] = value;
      }
      if (active) setLocal({ listing: source, language, translation: { language, fields, missing, complete: !missing.length } });
    }
    const node = element.current;
    let observer: IntersectionObserver | undefined;
    if (node && typeof IntersectionObserver !== "undefined") {
      observer = new IntersectionObserver(entries => {
        if (entries.some(entry => entry.isIntersecting)) {
          observer?.disconnect();
          void run();
        }
      }, { rootMargin: "120px" });
      observer.observe(node);
    } else { void run(); }
    return () => { active = false; observer?.disconnect(); };
  }, [listing, language, server]);
  const translation = local?.listing === listing && local?.language === language ? local.translation : server;
  return { element, translation };
}
