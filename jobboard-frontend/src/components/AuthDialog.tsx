import { useEffect, useRef, useState, type FormEvent } from "react";
import { apiRequest, ApiError } from "../api";
import { useAuth, type Session } from "../context/auth";
import Modal from "./Modal";

export type AuthMode = "login" | "register";

export default function AuthDialog({ mode, onClose }: { mode: AuthMode; onClose: () => void }) {
  const { signIn } = useAuth();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  const registering = mode === "register";
  const title = registering ? "Create an account" : "Log in";
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const controller = new AbortController();
    pending.current = controller;
    setError("");
    setBusy(true);
    try {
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
    <div className="modal-heading"><h2>{title}</h2><button className="close-button" aria-label="Close" onClick={onClose}>×</button></div>
    <form className="auth-form" onSubmit={submit}>
      <label>Email<input name="email" type="email" autoComplete="email" required /></label>
      <label>Password<input name="password" type="password" autoComplete={registering ? "new-password" : "current-password"} required /></label>
      {registering && <label>Account type<select name="role"><option value="seeker">Job seeker</option><option value="employer">Employer</option></select></label>}
      {error && <p className="error-text" role="alert">{error}</p>}
      <button className="primary-button" disabled={busy}>{busy ? "Please wait…" : title}</button>
    </form>
  </Modal>;
}
