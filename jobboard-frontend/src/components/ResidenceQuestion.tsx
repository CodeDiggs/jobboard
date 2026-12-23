import { useEffect, useState, type FormEvent } from "react";
import { getDirectory, type Country } from "../api";
import { useLocale } from "../i18n/locale";
import { countryName } from "../data/locations";
import { errorText, privateRequest } from "../market";

/** Accounts made before signup asked where people live answer once before applying through iJobBoard. */
export default function ResidenceQuestion({ onSaved }: { onSaved: () => void }) {
  const { t, language, feedback } = useLocale();
  const [countries, setCountries] = useState<Country[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    getDirectory("", controller.signal).then(setCountries).catch(() => { /* Saving rechecks. */ });
    return () => controller.abort();
  }, []);
  const options = countries.map(c => ({ code: c.code, name: countryName(c.name, c.code, language) }))
    .sort((a, b) => a.name.localeCompare(b.name, language));
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      await privateRequest("/me/residence", "PUT", Object.fromEntries(new FormData(event.currentTarget)));
      onSaved();
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  return <form className="direct-apply residence-question" onSubmit={submit}>
    <p>{t("Before you apply, tell us the country where you live. We ask everyone once.")}</p>
    <label>{t("Country where you live")}<select name="residence_country" required defaultValue="">
      <option value="">{t("Choose your country")}</option>
      {options.map(c => <option key={c.code} value={c.code}>{c.name}</option>)}</select></label>
    <button className="primary-button" disabled={busy}>{busy ? t("Please wait…") : t("Continue")}</button>
    {error && <p className="error-text" role="alert">{feedback(error)}</p>}
  </form>;
}
