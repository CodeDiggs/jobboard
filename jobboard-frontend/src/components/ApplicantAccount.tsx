import { useLocale } from "../i18n/locale";
import { useEffect, useState, type FormEvent } from "react";
import { ApiError, gatewayReadDelay } from "../api";
import { useAuth } from "../context/auth";
import { useResource } from "../hooks/useResource";
import { date, downloadPdf, errorText, getApplications, getHandoffs, getResume, privateRequest } from "../market";

function resumeChanged(error: unknown) {
  return error instanceof ApiError && error.code === "resume_changed";
}

export function ResumeEditor({ identity, applying = false, revision = 0, onReady, heading }: {
  identity: string; applying?: boolean; revision?: number; onReady?: (version: string | null) => void;
  heading?: "Upload your résumé to apply";
}) {
  const { t, feedback } = useLocale();
  const record = useResource(getResume, `${identity}/${revision}`, undefined, gatewayReadDelay);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const resume = record.data?.resume;
  useEffect(() => { onReady?.(busy ? null : resume?.version ?? null); }, [busy, resume?.version, onReady]);
  async function action(task: () => Promise<void>) {
    setBusy(true); setMessage(""); setError("");
    try { await task(); } catch (e) {
      if (resumeChanged(e)) record.retry();
      setError(errorText(e));
    } finally { setBusy(false); }
  }
  function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const file = data.get("resume");
    if (!(file instanceof File) || file.size > 5 * 1024 * 1024) {
      setError("Choose a PDF up to 5 MiB."); return;
    }
    void action(async () => {
      await privateRequest("/me/resume", "PUT", data);
      form.reset(); record.retry(); setMessage("Résumé saved.");
    });
  }
  return <section className="resume-panel">
    <h2>{t(heading ?? (applying ? "Résumé to share" : "My résumé"))}</h2>
    {!applying && <p className="muted">{t("Only you can access this file. Applying to a direct listing shares a copy with that employer.")}</p>}
    {record.failed ? <button className="text-button" onClick={record.retry}>{t("Retry loading résumé")}</button> :
      !record.data ? <p className="muted">{t("Loading résumé…")}</p> : resume
        ? <div className="file-row"><strong>{resume.filename}</strong>
          <button className="detail-link" disabled={busy} onClick={() => void action(() => downloadPdf("/me/resume/download", resume.filename, resume.version))}>{t("Download")}</button>
          {!applying && <button className="text-button" disabled={busy} onClick={() => {
            if (window.confirm(t("Delete the résumé from your profile? Previously submitted copies stay with those applications.")))
              void action(async () => { await privateRequest("/me/resume", "DELETE"); record.retry(); setMessage("Profile résumé deleted."); });
          }}>{t("Delete")}</button>}</div> : <p className="muted">{t("You haven’t uploaded a résumé yet.")}</p>}
    <form className="upload-form" onSubmit={upload}>
      <label>{t(resume ? "Replace PDF" : "Choose PDF")}<input name="resume" type="file" accept=".pdf,application/pdf" required /></label>
      <small>{t("PDF · up to 5 MiB and 30 pages")}</small>
      <button className="secondary-button" disabled={busy}>{t(busy ? "Please wait…" : "Save résumé")}</button>
    </form>
    {message && <p className="feedback" role="status">{feedback(message)}</p>}
    {error && <p className="error-text" role="alert">{feedback(error)}</p>}
  </section>;
}

export function DirectApplication({ id, company }: { id: string | number; company: string }) {
  const { t, feedback } = useLocale();
  const { user } = useAuth();
  const [resumeVersion, setResumeVersion] = useState<string | null>(null);
  const [resumeRevision, setResumeRevision] = useState(0);
  const [consentedVersion, setConsentedVersion] = useState<string | null>(null);
  const consented = resumeVersion !== null && consentedVersion === resumeVersion;
  const [sent, setSent] = useState(false);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  if (!user || user.role !== "seeker") return null;
  if (sent) return <p className="feedback" role="status">{t("Application submitted. You can manage it in My account.")}</p>;
  if (!open) return <button className="primary-button" onClick={() => setOpen(true)}>{t("Apply with my résumé")}</button>;
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!consented) return;
    const data = new FormData(event.currentTarget);
    setBusy(true); setError("");
    try {
      await privateRequest("/jobs/" + id + "/applications", "POST", {
        name: data.get("name"), consent: true, resume_version: consentedVersion,
      });
      setSent(true);
    } catch (e) {
      if (resumeChanged(e)) {
        setConsentedVersion(null);
        setResumeRevision(value => value + 1);
      }
      setError(errorText(e));
    } finally { setBusy(false); }
  }
  return <div className="direct-apply">
    <ResumeEditor identity={String(user.id)} applying revision={resumeRevision} onReady={setResumeVersion} />
    <form className="auth-form" onSubmit={submit}>
      <label>{t("Your name")}<input name="name" autoComplete="name" maxLength={120} required /></label>
      <label className="consent"><input name="consent" type="checkbox" required disabled={!resumeVersion}
        checked={consented} onChange={event => {
          setConsentedVersion(event.target.checked ? resumeVersion : null);
          if (event.target.checked) setError("");
        }} />
        <span>{t("Share my name, {email}, and a copy of my résumé with {company} for this job.", { email: user.email, company })}</span></label>
      {!resumeVersion && <p className="muted">{t("Save your résumé above before you share it.")}</p>}
      {error && <p className="error-text" role="alert">{feedback(error)}</p>}
      <button className="primary-button" disabled={busy || !consented}>{t(busy ? "Submitting…" : "Submit application")}</button>
    </form>
  </div>;
}

export default function ApplicantAccount({ identity, email }: { identity: string; email: string }) {
  const { t, language, feedback } = useLocale();
  const list = useResource(getApplications, identity, undefined, gatewayReadDelay);
  const opened = useResource(getHandoffs, identity, undefined, gatewayReadDelay);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  async function withdraw(id: string) {
    if (!window.confirm(t("Withdraw this application? The employer will lose access here. Copies already downloaded remain with the employer."))) return;
    setBusy(id); setError("");
    try { await privateRequest("/me/applications/" + id, "DELETE"); list.retry(); }
    catch (e) { setError(errorText(e)); } finally { setBusy(""); }
  }
  async function forget(job: number) {
    setBusy(String(job)); setError("");
    try { await privateRequest("/me/handoffs/" + job, "DELETE"); opened.retry(); }
    catch (e) { setError(errorText(e)); } finally { setBusy(""); }
  }
  return <><header className="page-heading"><h1>{t("Applicant account")}</h1><p>{email}</p></header>
    <div className="account-grid"><div className="market-panel"><ResumeEditor identity={identity} /></div>
    <section className="market-panel"><h2>{t("My applications")}</h2>
      {list.failed ? <button className="secondary-button" onClick={list.retry}>{t("Retry applications")}</button> :
        !list.data ? <p>{t("Loading applications…")}</p> : !list.data.length ? <p className="muted">{t("Direct applications appear here after you submit them.")}</p> :
        <ul className="records">{list.data.map(a => <li key={a.id}><strong>{a.title}</strong><p>{a.company} · {date(a.created_at, language)}</p>
          <small>{a.filename}</small><button className="detail-link" disabled={!!busy} onClick={() => void withdraw(a.id)}>{t("Withdraw application")}</button></li>)}</ul>}
      {error && <p className="error-text" role="alert">{feedback(error)}</p>}
      <h3>{t("Opened on employer sites")}</h3>
      {opened.failed ? <button className="secondary-button" onClick={opened.retry}>{t("Retry applications")}</button> :
        !opened.data ? <p>{t("Loading applications…")}</p> : !opened.data.length
          ? <p className="muted">{t("Jobs you open with Apply on employer’s site appear here with their deadlines.")}</p> :
        <ul className="records">{opened.data.map(h => <li key={h.job_id}><strong>{h.title}</strong>
          <p>{h.company ? h.company + " · " : ""}{t("Opened {date}", { date: date(h.opened_at, language) })}</p>
          {h.expires_at && <small>{t("Closes {date}", { date: date(h.expires_at, language) })}</small>}
          <button className="detail-link" disabled={!!busy} onClick={() => void forget(h.job_id)}>{t("Remove from list")}</button></li>)}</ul>}
    </section></div></>;
}
