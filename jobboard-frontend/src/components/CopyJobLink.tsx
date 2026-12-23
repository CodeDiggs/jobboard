import { useState } from "react";
import { useLocale } from "../i18n/locale";

export default function CopyJobLink({ id, country }: { id: string | number; country?: string | null }) {
  const { t } = useLocale();
  const [state, setState] = useState<"ready" | "copied" | "manual">("ready");
  // Share public identifiers only. Never forward campaign tags, checkout data or language preferences.
  const url = new URL("/", window.location.origin);
  if (country) url.searchParams.set("country", country);
  url.searchParams.set("job", String(id));

  async function copy() {
    try {
      await navigator.clipboard.writeText(url.href);
      setState("copied");
    } catch {
      setState("manual");
    }
  }
  return <span className="copy-job-link">
    <button type="button" className="secondary-button" onClick={copy} aria-live="polite">
      {state === "copied" ? t("Link copied") : t("Copy job link")}
    </button>
    {state === "manual" && <input aria-label={t("Copy job link")} value={url.href} readOnly
      autoFocus onFocus={event => event.currentTarget.select()} onClick={event => event.currentTarget.select()} />}
  </span>;
}
