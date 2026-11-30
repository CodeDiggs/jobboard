import { useState, type FormEvent } from "react";
import { errorText, privateRequest } from "../market";

export default function AccountAccess() {
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function generate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    setError(""); setBusy(true);
    try {
      const result = await privateRequest<{ code: string }>("/account/recovery-code", "POST", { password: new FormData(form).get("password") });
      setCode(result.code); form.reset();
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  return <details className="market-panel account-access" onToggle={e => { if (!e.currentTarget.open) setCode(""); }}>
    <summary>Account recovery</summary>
    <p>Save a one-time password recovery code somewhere private. Generating a new code replaces the previous one.</p>
    <form className="auth-form" onSubmit={generate}><label>Current password<input name="password" type="password" autoComplete="current-password" required /></label>
      <button className="secondary-button" disabled={busy}>Generate recovery code</button></form>
    {code && <p role="status">Save this code now. <code>{code}</code></p>}
    {error && <p className="error-text" role="alert">{error}</p>}
  </details>;
}
