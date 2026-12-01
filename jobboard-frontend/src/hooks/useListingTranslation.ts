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
    if (!listing || !server?.missing?.length || !hasDeviceTranslation()) return;
    const source = listing, base = server;
    let active = true;
    async function run() {
      const fields = { ...base.fields };
      const missing: ListingText[] = [];
      for (const key of base.missing ?? []) {
        if (!active) return;
        // A partial field already contains a reviewed employer condition alongside original prose.
        if (base.fields[key] !== undefined) { missing.push(key); continue; }
        const text = source[key];
        if (!text) continue;
        const value = await deviceText(text, language);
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
