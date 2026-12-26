import { useLocale } from "../i18n/locale";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { apiRequest, ApiError, getDirectory, type Country } from "../api";
import { countryName } from "../data/locations";
import { useAuth, type Session } from "../context/auth";
import Modal from "./Modal";

export type AuthMode = "login" | "register" | "reset";

export default function AuthDialog({ mode: initialMode, onClose, role = "seeker" }: {
  mode: AuthMode; onClose: () => void; role?: "seeker" | "employer";
}) {
  const { t, feedback, language } = useLocale();
  const [mode, setMode] = useState(initialMode);
  const { signIn } = useAuth();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const registering = mode === "register";
  const resetting = mode === "reset";
  const [notice, setNotice] = useState("");
  // Visitors in Vietnam, or reading in Vietnamese, give separate consent to storage outside Vietnam.
  const [transferConsent, setTransferConsent] = useState(false);
  // Job seeker signup is closed for now in the EU, the UK and Vietnam. Employers can still sign up there.
  const [seekerSignup, setSeekerSignup] = useState(true);
  const [accountRole, setAccountRole] = useState(role);
  const seeker = accountRole === "seeker" && seekerSignup;
  // Job seekers say where they live, so the exclusion holds even when the visitor's country is unknown.
  const [countries, setCountries] = useState<Country[]>([]);
  const [closedCountries, setClosedCountries] = useState<string[]>([]);
  const [residence, setResidence] = useState("");
  useEffect(() => {
    if (!registering) return;
    const controller = new AbortController();
    apiRequest<{ transfer_consent?: boolean; applicant_signup?: boolean; signup_closed_countries?: string[] }>(
      "/terms?format=json&" + new URLSearchParams({ lang: language }), { signal: controller.signal, cache: "no-store" })
      .then(terms => {
        setTransferConsent(!!terms.transfer_consent); setSeekerSignup(terms.applicant_signup !== false);
        setClosedCountries(terms.signup_closed_countries ?? []);
      })
      .catch(() => { /* Signup rechecks. */ });
    getDirectory("", controller.signal).then(setCountries).catch(() => { /* Signup rechecks. */ });
    return () => controller.abort();
  }, [registering, language]);
  const residenceClosed = seeker && closedCountries.includes(residence);
  const residenceOptions = countries.map(c => ({ code: c.code, name: countryName(c.name, c.code, language) }))
    .sort((a, b) => a.name.localeCompare(b.name, language));
  const title = t(registering ? "Create an account" : resetting ? "Reset password" : "Log in");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const controller = new AbortController();
    pending.current = controller;
    setError("");
    setBusy(true);
    try {
      if (resetting) {
        await apiRequest("/api/account/reset-password", { method: "POST", signal: controller.signal,
          headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.fromEntries(form)) });
        if (!controller.signal.aborted) { setMode("login"); setNotice("Password reset. Log in with your new password."); }
        return;
      }
      const fields: Record<string, unknown> = Object.fromEntries(form);
      if (registering) {
        // Signup is where the Terms of Use are accepted, for the edition on display now.
        const terms = await apiRequest<{ edition: string }>("/terms?format=json&" + new URLSearchParams({ lang: language }),
          { signal: controller.signal, cache: "no-store" });
        Object.assign(fields, { terms_edition: terms.edition, agree_terms: form.get("agree_terms") === "yes",
          minimum_age: form.get("minimum_age") === "yes", transfer_consent: form.get("transfer_consent") === "yes",
          residence_country: form.get("residence_country") || undefined, lang: language });
      }
      const session = await apiRequest<Session>("/api/" + mode, {
        method: "POST", signal: controller.signal, headers: { "Content-Type": "application/json" },
        body: JSON.stringify(fields),
      });
      if (controller.signal.aborted) return;
      signIn(session);
      onClose();
    } catch (error) {
      if (controller.signal.aborted) return;
      setError(error instanceof ApiError ? error.message : "Could not reach the job board. Try again.");
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }
  return <Modal label={title} onClose={onClose}>
    <div className="modal-heading"><h2>{title}</h2><button className="close-button" aria-label={t("Close")} onClick={onClose}>×</button></div>
    <form key={mode} className="auth-form" onSubmit={submit}>
      {notice && <p className="feedback" role="status">{feedback(notice)}</p>}
      <label>{t("Email")}<input name="email" type="email" maxLength={120} autoComplete="email" required /></label>
      {resetting && <label>{t("Recovery code")}<input name="code" autoComplete="off" required /></label>}
      <label>{t(resetting ? "New password" : "Password")}<input name="password" type="password" minLength={registering || resetting ? 12 : undefined} placeholder={registering || resetting ? t("At least 12 characters") : undefined} autoComplete={registering || resetting ? "new-password" : "current-password"} required /></label>
      {registering && <label>{t("Account type")}<select name="role" value={seekerSignup ? accountRole : "employer"}
        onChange={event => setAccountRole(event.target.value as "seeker" | "employer")}>
        {seekerSignup && <option value="seeker">{t("Job seeker")}</option>}<option value="employer">{t("Employer or advertiser")}</option></select></label>}
      {registering && !seekerSignup && <p className="muted">{t("Job seeker accounts are not available in your country yet. You can still apply on each publisher’s site.")}</p>}
      {registering && seeker && <label>{t("Country where you live")}<select name="residence_country" required value={residence}
        onChange={event => setResidence(event.target.value)}>
        <option value="">{t("Choose your country")}</option>
        {residenceOptions.map(c => <option key={c.code} value={c.code}>{c.name}</option>)}</select></label>}
      {registering && residenceClosed && <p className="muted" role="status">{t("Job seeker accounts are not available in your country yet. You can still apply on each publisher’s site.")}</p>}
      {registering && <label className="consent"><input name="agree_terms" type="checkbox" value="yes" required />
        <span>{t("I accept the Terms of Use.")} <a href={"/terms?" + new URLSearchParams({ lang: language })} target="_blank" rel="noopener noreferrer">{t("Read the terms")}</a></span></label>}
      {registering && <p className="muted">{t("How we use your data:")} <a href="/privacy" target="_blank" rel="noopener noreferrer" hrefLang="en">{t("Privacy notice")}</a>{language !== "en" && <> {t("(in English)")}</>}</p>}
      {registering && <label className="consent"><input name="minimum_age" type="checkbox" value="yes" required />
        <span>{t(seeker ? "I am 16 or older" : "I am 16 or older and have authority to post for the business or organization I represent")}</span></label>}
      {registering && transferConsent && <label className="consent"><input name="transfer_consent" type="checkbox" value="yes" required />
        <span>{t("I agree that iJobBoard stores my account and résumé on servers in the United States, outside Vietnam.")}</span></label>}
      {error && <p className="error-text" role="alert">{feedback(error)}</p>}
      <button className="primary-button" disabled={busy || residenceClosed}>{busy ? t("Please wait…") : title}</button>
    </form>
    {mode === "login" && <button className="text-button switch-auth" disabled={busy} onClick={() => {
      setMode("reset"); setError(""); setNotice("");
    }}>{t("Use a recovery code")}</button>}
    <button className="text-button switch-auth" disabled={busy} onClick={() => {
      setMode(registering || resetting ? "login" : "register"); setError(""); setNotice("");
    }}>{t(registering || resetting ? "Back to log in" : "New here? Create an account")}</button>
  </Modal>;
}
