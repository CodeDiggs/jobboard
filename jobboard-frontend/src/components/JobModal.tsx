import { useListingTranslation } from "../hooks/useListingTranslation";
import { useContext, useMemo, useRef, useState } from "react";
import { useLocale } from "../i18n/locale";
import ListingLanguage from "./ListingLanguage";
import { getLocalizedJob, type Job } from "../api";
import { useAuth } from "../context/auth";
import { ListingUpdates } from "../hooks/useListingUpdates";
import { useResource } from "../hooks/useResource";
import { supportLabels } from "../data/browseFilters";
import { jobLocation, jobPay } from "../data/jobs";
import { DirectApplication, ResumeEditor } from "./ApplicantAccount";
import AuthDialog, { type AuthMode } from "./AuthDialog";
import { privateRequest } from "../market";
import Modal from "./Modal";

function applicationUrl(value?: string | null) {
  if (!value) return undefined;
  try {
    const url = new URL(value);
    if (["https:", "http:"].includes(url.protocol)) return url.href;
  } catch { /* Some older local rows have no valid application URL. */ }
}

function carryCardTranslation(current: Job | null, card: Job | undefined, language: string) {
  const base = current?.translation, previous = card?.translation;
  if (!current || !card || current.id !== card.id || current.source !== card.source || current.company !== card.company || base?.language !== language ||
      previous?.language !== language || base.revision !== previous.revision || !base.missing?.length) return current;
  const fields = { ...base.fields };
  const missing = base.missing.filter(key => {
    if ((key !== "title" && key !== "salary_text") || !card[key] || card[key] !== current[key] ||
        previous.missing?.includes(key) || (!previous.complete && !previous.fields[key])) return true;
    if (previous.fields[key] !== undefined) fields[key] = previous.fields[key];
    else delete fields[key];
    return false;
  });
  if (missing.length === base.missing.length) return current;
  return { ...current, translation: { ...base, fields, missing, complete: !missing.length,
    original_title_range: missing.includes("title") ? base.original_title_range : undefined,
    original_title_qualifier_language: missing.includes("title") ? base.original_title_qualifier_language : undefined } };
}

/** Imported listings whose application iJobBoard controls: an account and a résumé come first. */
function GatedApplication({ job, url, onResume, onAuth }: {
  job: Job; url?: string; onResume: () => void; onAuth: (mode: AuthMode) => void;
}) {
  const { t } = useLocale();
  const { user } = useAuth();
  const seen = useRef<string | null>(null);
  const [opened, setOpened] = useState(false);
  if (!user) return <>
    <button className="primary-button" onClick={() => onAuth("register")}>{t("Create a free account to apply")}</button>
    <button className="text-button" onClick={() => onAuth("login")}>{t("Already have an account? Log in")}</button>
  </>;
  if (user.role !== "seeker") return <p className="muted">{t("Applicants can apply with a job seeker account.")}</p>;
  if (!url) return <div className="direct-apply">
    <p><strong>{t("Upload your résumé to apply")}</strong></p>
    <ResumeEditor identity={String(user.id)} applying onReady={version => {
      // Reload the listing once a résumé is on file to receive the application link.
      if (version && version !== seen.current) { seen.current = version; onResume(); }
    }} />
  </div>;
  return <>
    <a className="primary-button" href={url} target="_blank" rel="noopener noreferrer" onClick={() => {
      setOpened(true);
      void privateRequest("/jobs/" + job.id + "/apply", "POST").catch(() => { /* The link still opens. */ });
    }}>{t("Apply on employer’s site")} <span aria-hidden="true">↗</span></a>
    {opened
      ? <p className="feedback" role="status">{t("Saved to My applications. Finish your application on the employer’s site.")}</p>
      : <p className="muted">{t("Your résumé stays on iJobBoard. The employer receives only what you submit on their site.")}</p>}
  </>;
}

export default function JobModal({ job, openedCard, onClose, original, toggleOriginal }: {
  job: Job | null; openedCard?: Job; onClose: () => void; original?: boolean; toggleOriginal?: () => void;
}) {
  const { t, language } = useLocale();
  const [localOriginal, setLocalOriginal] = useState(false);
  const showOriginal = original ?? localOriginal;
  const [signingIn, setSigningIn] = useState<AuthMode | null>(null);
  const [resumeRevision, setResumeRevision] = useState(0);
  const { user } = useAuth();
  const needsDetail = job != null && (job.description === undefined || (job.apply_gate === "account_resume" && user?.role === "seeker"));
  const revision = useContext(ListingUpdates);
  const detail = useResource(getLocalizedJob, needsDetail ? new URLSearchParams({ id: String(job.id), lang: language,
    viewer: `${user?.id ?? ""}/${resumeRevision}` }).toString() : null, revision);
  const full = needsDetail ? detail.data : job;
  const shown = useMemo(() => carryCardTranslation(full ?? job, openedCard, language), [full, job, openedCard, language]);
  const { translation } = useListingTranslation(shown, language);
  if (!job || !shown) return null;
  if (signingIn) return <AuthDialog mode={signingIn} onClose={() => setSigningIn(null)} />;
  const url = applicationUrl(full?.apply_url);
  const gated = full?.apply_gate === "account_resume";
  const publisherOnly = full?.application_method === "publisher";
  const fields = showOriginal ? {} : translation?.fields ?? {};
  const title = fields.title ?? shown.title;
  const pay = fields.salary_text ?? jobPay(shown, language);
  return <Modal label={title} onClose={onClose}>
    <div className="modal-heading"><div>
      {shown.company && <p className="company">{shown.company}</p>}<h2>{title}</h2>
    </div><button className="close-button" aria-label={t("Close")} onClick={onClose}>×</button></div>
    <ListingLanguage translation={translation} original={showOriginal} onToggle={toggleOriginal ?? (() => setLocalOriginal(v => !v))} />
    <dl className="job-facts">
      {jobLocation(shown, language) && <><dt>{t("Location")}</dt><dd>{jobLocation(shown, language)}</dd></>}
      {pay && <><dt>{t("Salary")}</dt><dd>{pay}</dd></>}
      {shown.visa_type && <><dt>{t("Visa")}</dt><dd>{fields.visa_type ?? shown.visa_type}</dd></>}
      {!!shown.support_facts?.length && <><dt>{t("Visa and housing")}</dt><dd>{shown.support_facts.map(fact => <div key={fact}>{t(supportLabels[fact])}</div>)}</dd></>}
      {job.source && job.source !== "local" && <><dt>{t("Source")}</dt><dd><a href={job.source_url} target="_blank" rel="noopener noreferrer">{job.credit ?? job.source_name ?? job.source}{job.source_date && " · " + job.source_date}</a>{job.terms_url && <> · <a href={job.terms_url} target="_blank" rel="noopener noreferrer">{t("Usage terms")}</a></>}</dd></>}
    </dl>
    {full?.locations && <details className="job-places"><summary>{t("All locations ({count})", { count: full.locations.length })}</summary>
      <ul>{full.locations.map(p => <li key={p.country + "/" + p.region}>{jobLocation({ ...job, ...p }, language)}</li>)}</ul></details>}
    {detail.failed ? <div role="alert"><p>{t("Job details could not be loaded.")}</p>
      <button className="secondary-button" onClick={detail.retry}>{t("Try again")}</button></div> :
      full === undefined ? <p role="status">{t("Loading job details…")}</p> :
      full === null ? <p role="status">{t("This listing is no longer available.")}</p> :
      full.description ? <p className="description">{fields.description ?? full.description}</p> :
      publisherOnly && (url || gated) && <p className="muted">{t("See the publisher’s notice for the job description.")}</p>}
    {full && gated ? <GatedApplication job={full} url={url} onAuth={setSigningIn} onResume={() => setResumeRevision(value => value + 1)} /> : <>
    {url && (publisherOnly || user?.role === "seeker") && <a className="primary-button" href={url} target="_blank" rel="noopener noreferrer">{t("Apply on original site")} <span aria-hidden="true">↗</span></a>}
    {full?.application_method === "direct" && (user?.role === "seeker"
      ? <DirectApplication key={`${user.id}/${full.id}`} id={full.id} company={full.company ?? t("this employer")} />
      : user && <p className="muted">{t("Applicants can apply with a job seeker account.")}</p>)}
    {full?.application_method === "paused" && <p className="muted">{t("Direct applications are paused for this listing.")}</p>}
    {full?.application_method === "unavailable" && <p className="muted">{t("Applications through iJobBoard are not available in your country yet.")}</p>}
    {((url && !publisherOnly) || full?.application_method === "direct") && !user && <button className="primary-button" onClick={() => setSigningIn("login")}>{t("Log in to apply")}</button>}
    {full && !url && (!full.application_method || publisherOnly) && (job.source_url
      ? <a className="secondary-button" href={job.source_url} target="_blank" rel="noopener noreferrer">{t("Find this listing on {source}", { source: job.source_name ?? job.source ?? "" })} ↗</a>
      : <p className="muted">{t("An application link is unavailable for this listing.")}</p>)}
    </>}
  </Modal>;
}
