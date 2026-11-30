import { useEffect, useState, type FormEvent } from "react";
import { useAuth } from "../context/auth";
import { useResource } from "../hooks/useResource";
import { date, downloadPdf, errorText, getApplications, getResume, privateRequest } from "../market";

export function ResumeEditor({ identity, applying = false, onReady }: { identity: string; applying?: boolean; onReady?: (version: string | null) => void }) {
  const record = useResource(getResume, identity);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const resume = record.data?.resume;
  useEffect(() => { onReady?.(busy ? null : resume?.version ?? null); }, [busy, resume?.version, onReady]);
  async function action(task: () => Promise<void>) {
    setBusy(true); setMessage(""); setError("");
    try { await task(); } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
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
    <h2>{applying ? "Résumé to share" : "My résumé"}</h2>
    {!applying && <p className="muted">Only you can access this file. Applying to a direct listing shares a copy with that employer.</p>}
    {record.failed ? <button className="text-button" onClick={record.retry}>Retry loading résumé</button> :
      !record.data ? <p className="muted">Loading résumé…</p> : resume
        ? <div className="file-row"><strong>{resume.filename}</strong>
          <button className="detail-link" disabled={busy} onClick={() => void action(() => downloadPdf("/me/resume/download", resume.filename))}>Download</button>
          {!applying && <button className="text-button" disabled={busy} onClick={() => {
            if (window.confirm("Delete the résumé from your profile? Previously submitted copies stay with those applications."))
              void action(async () => { await privateRequest("/me/resume", "DELETE"); record.retry(); setMessage("Profile résumé deleted."); });
          }}>Delete</button>}</div> : <p className="muted">You haven’t uploaded a résumé yet.</p>}
    <form className="upload-form" onSubmit={upload}>
      <label>{resume ? "Replace PDF" : "Choose PDF"}<input name="resume" type="file" accept=".pdf,application/pdf" required /></label>
      <small>PDF · up to 5 MiB and 30 pages</small>
      <button className="secondary-button" disabled={busy}>{busy ? "Please wait…" : "Save résumé"}</button>
    </form>
    {message && <p className="feedback" role="status">{message}</p>}
    {error && <p className="error-text" role="alert">{error}</p>}
  </section>;
}

export function DirectApplication({ id, company }: { id: string | number; company: string }) {
  const { user } = useAuth();
  const [resumeVersion, setResumeVersion] = useState<string | null>(null);
  const [sent, setSent] = useState(false);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  if (!user || user.role !== "seeker") return null;
  if (sent) return <p className="feedback" role="status">Application submitted. You can manage it in My account.</p>;
  if (!open) return <button className="primary-button" onClick={() => setOpen(true)}>Apply with my résumé</button>;
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true); setError("");
    try {
      await privateRequest("/jobs/" + id + "/applications", "POST", { name: data.get("name"), consent: data.has("consent"), resume_version: resumeVersion });
      setSent(true);
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  return <div className="direct-apply">
    <ResumeEditor identity={String(user.id)} applying onReady={setResumeVersion} />
    <form className="auth-form" onSubmit={submit}>
      <label>Your name<input name="name" autoComplete="name" maxLength={120} required /></label>
      <label className="consent"><input name="consent" type="checkbox" required />
        <span>Share my name, {user.email}, and a copy of my résumé with {company} for this job.</span></label>
      {error && <p className="error-text" role="alert">{error}</p>}
      <button className="primary-button" disabled={busy || !resumeVersion}>{busy ? "Submitting…" : "Submit application"}</button>
    </form>
  </div>;
}

export default function ApplicantAccount({ identity, email }: { identity: string; email: string }) {
  const list = useResource(getApplications, identity);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  async function withdraw(id: string) {
    if (!window.confirm("Withdraw this application? The employer will lose access here. Copies already downloaded remain with the employer.")) return;
    setBusy(id); setError("");
    try { await privateRequest("/me/applications/" + id, "DELETE"); list.retry(); }
    catch (e) { setError(errorText(e)); } finally { setBusy(""); }
  }
  return <><header className="page-heading"><h1>Applicant account</h1><p>{email}</p></header>
    <div className="account-grid"><div className="market-panel"><ResumeEditor identity={identity} /></div>
    <section className="market-panel"><h2>My applications</h2>
      {list.failed ? <button className="secondary-button" onClick={list.retry}>Retry applications</button> :
        !list.data ? <p>Loading applications…</p> : !list.data.length ? <p className="muted">Direct applications appear here after you submit them.</p> :
        <ul className="records">{list.data.map(a => <li key={a.id}><strong>{a.title}</strong><p>{a.company} · {date(a.created_at)}</p>
          <small>{a.filename}</small><button className="detail-link" disabled={!!busy} onClick={() => void withdraw(a.id)}>Withdraw application</button></li>)}</ul>}
      {error && <p className="error-text" role="alert">{error}</p>}
    </section></div></>;
}
