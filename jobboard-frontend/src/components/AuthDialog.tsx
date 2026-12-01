import { useLocale } from "../i18n/locale";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { apiRequest, ApiError } from "../api";
import { useAuth, type Session } from "../context/auth";
import Modal from "./Modal";

export type AuthMode = "login" | "register" | "reset";

export default function AuthDialog({ mode: initialMode, onClose, role = "seeker" }: {
  mode: AuthMode; onClose: () => void; role?: "seeker" | "employer";
}) {
  const { t, feedback } = useLocale();
  const [mode, setMode] = useState(initialMode);
  const { signIn } = useAuth();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const registering = mode === "register";
  const resetting = mode === "reset";
  const [notice, setNotice] = useState("");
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
      const session = await apiRequest<Session>("/api/" + mode, {
        method: "POST", signal: controller.signal, headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.fromEntries(form)),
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
      {registering && <label>{t("Account type")}<select name="role" defaultValue={role}><option value="seeker">{t("Job seeker")}</option><option value="employer">{t("Employer or advertiser")}</option></select></label>}
      {error && <p className="error-text" role="alert">{feedback(error)}</p>}
      <button className="primary-button" disabled={busy}>{busy ? t("Please wait…") : title}</button>
    </form>
    {mode === "login" && <button className="text-button switch-auth" disabled={busy} onClick={() => {
      setMode("reset"); setError(""); setNotice("");
    }}>{t("Use a recovery code")}</button>}
    <button className="text-button switch-auth" disabled={busy} onClick={() => {
      setMode(registering || resetting ? "login" : "register"); setError(""); setNotice("");
    }}>{t(registering || resetting ? "Back to log in" : "New here? Create an account")}</button>
  </Modal>;
}
