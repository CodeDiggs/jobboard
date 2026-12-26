import { useListingTranslation } from "../hooks/useListingTranslation";
import { useContext, useEffect, useMemo, useRef, useState } from "react";
import { useLocale } from "../i18n/locale";
import ListingLanguage from "./ListingLanguage";
import { getLocalizedJob, type Job } from "../api";
import { useAuth } from "../context/auth";
import { ListingUpdates } from "../hooks/useListingUpdates";
import { useResource } from "../hooks/useResource";
import { isEligibilityFact, supportLabels } from "../data/browseFilters";
import { jobLocation, jobPay } from "../data/jobs";
import { recordHanoiEvent } from "../data/hanoiCampaign";
import { DirectApplication, ResumeEditor } from "./ApplicantAccount";
import ResidenceQuestion from "./ResidenceQuestion";
import AuthDialog, { type AuthMode } from "./AuthDialog";
import { privateRequest } from "../market";
import Modal from "./Modal";
import CopyJobLink from "./CopyJobLink";
import { pageTitle } from "../site";
import "./jobPreview.css";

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
  if (job.residence_required) return <ResidenceQuestion onSaved={onResume} />;
  if (!url) return <div className="direct-apply">
    <ResumeEditor identity={String(user.id)} applying heading="Upload your résumé to apply" onReady={version => {
      // Reload the listing once a résumé is on file to receive the application link.
      if (version && version !== seen.current) { seen.current = version; onResume(); }
    }} />
  </div>;
  return <>
    <a className="primary-button" href={url} target="_blank" rel="noopener noreferrer" onClick={event => {
      if (event.isTrusted) recordHanoiEvent("employer_click", job.source, url);
      setOpened(true);
      void privateRequest("/jobs/" + job.id + "/apply", "POST").catch(() => { /* The link still opens. */ });
    }}>{t("Apply on employer’s site")} <span aria-hidden="true">↗</span></a>
    {opened
      ? <p className="feedback" role="status">{t("Saved to My applications. Finish your application on the employer’s site.")}</p>
      : <p className="muted">{t("Your résumé stays on iJobBoard. The employer receives only what you submit on their site.")}</p>}
  </>;
}

/** Signed out: the excerpt fades out, then a sign-in prompt, or where signup is closed a note and the original posting. */
function DetailsGate({ job, text, onAuth }: { job: Job; text?: string; onAuth: (mode: AuthMode) => void }) {
  const { t, language } = useLocale();
  const original = applicationUrl(job.original_url);
  // Reviewed (or on-device) wording is in the reading language; the original excerpt carries its own.
  const translated = !!text && text !== job.description;
  return <div className="job-preview">
    {(text ?? job.description) && <p className="job-excerpt" lang={translated ? language : job.excerpt_language ?? undefined}>{text ?? job.description}</p>}
    <div className="job-preview-gate">
      {job.details_gate === "signup_closed" ? <>
        <p className="muted">{t(original ? "Job seeker accounts are not available in your country yet. You can still apply on each publisher’s site."
          : "Job seeker accounts are not available in your country yet.")}</p>
        {original && <a className="primary-button" href={original} target="_blank" rel="noopener noreferrer"
          onClick={event => { if (event.isTrusted) recordHanoiEvent("employer_click", job.source, original); }}>{t("See this job on the publisher’s site")} <span aria-hidden="true">↗</span></a>}
      </> : <>
        <p>{t("Log in or create a free account to read the full job and see how to apply.")}</p>
        <button className="primary-button" onClick={() => onAuth("register")}>{t("Create a free account")}</button>
        <button className="text-button" onClick={() => onAuth("login")}>{t("Already have an account? Log in")}</button>
      </>}
    </div>
  </div>;
}

export default function JobModal({ job, jobId, country, openedCard, onClose, onBrowse, original, toggleOriginal }: {
  job?: Job | null; jobId?: string; country?: string | null; openedCard?: Job; onClose: () => void;
  onBrowse?: () => void; original?: boolean; toggleOriginal?: () => void;
}) {
  const { t, language } = useLocale();
  const [localOriginal, setLocalOriginal] = useState(false);
  const showOriginal = original ?? localOriginal;
  const [signingIn, setSigningIn] = useState<AuthMode | null>(null);
  const [resumeRevision, setResumeRevision] = useState(0);
  const { user } = useAuth();
  const id = jobId ?? job?.id;
  const revision = useContext(ListingUpdates);
  // Gated listings reload for a job seeker, so a résumé on file brings the application link.
  const needsDetail = id != null && (job?.description === undefined || (job?.apply_gate === "account_resume" && user?.role === "seeker"));
  const query = needsDetail ? new URLSearchParams({ id: String(id), lang: language, country: country ?? "",
    viewer: `${user?.id ?? ""}/${resumeRevision}` }).toString() : null;
  const detail = useResource(getLocalizedJob, query, revision);
  const full = query ? detail.data : job;
  const shown = useMemo(() => carryCardTranslation(full ?? null, openedCard, language), [full, openedCard, language]);
  const { translation } = useListingTranslation(shown, language);
  // Signed out where signup is closed, the original posting stands in for the application link.
  const url = applicationUrl(full?.apply_url ?? full?.original_url);
  const source = full?.source;
  useEffect(() => { recordHanoiEvent("vacancy_view", source, url); }, [source, url]);
  const pageName = shown ? (showOriginal ? undefined : translation?.fields?.title) ?? shown.title : null;
  useEffect(() => { if (pageName) document.title = pageTitle(language, pageName); }, [pageName, language]);
  if (id == null) return null;
  if (!shown || !full) {
    const message = detail.failed ? t("Job details could not be loaded.") :
      full === null ? t("This listing is no longer available.") : t("Loading job details…");
    return <Modal label={message} onClose={onClose}>
      <div className="modal-heading"><p role={detail.failed ? "alert" : "status"}>{message}</p>
        <button className="close-button" aria-label={t("Close")} onClick={onClose}>×</button></div>
      {detail.failed && <button className="secondary-button" onClick={detail.retry}>{t("Try again")}</button>}
      {full === null && onBrowse && <button className="secondary-button" onClick={onBrowse}>{t("Browse other countries")}</button>}
    </Modal>;
  }
  if (signingIn) return <AuthDialog mode={signingIn} onClose={() => setSigningIn(null)} />;
  const gated = full.apply_gate === "account_resume";
  const publisherOnly = full.application_method === "publisher";
  const shortNotice = publisherOnly && !!url && !full.description;
  const copyLink = <CopyJobLink id={full.id} country={full.country_code ?? (full.source === "leforem" ? "BE" : full.country)} />;
  const fields = showOriginal ? {} : translation?.fields ?? {};
  const title = fields.title ?? shown.title;
  const pay = fields.salary_text ?? jobPay(shown, language);
  const eligibility = (shown.support_facts ?? []).filter(isEligibilityFact);
  const benefits = (shown.support_facts ?? []).filter(fact => !isEligibilityFact(fact));
  return <Modal label={title} onClose={onClose}>
    <div className="modal-heading"><div>
      {shown.company && <p className="company">{shown.company}</p>}<h2>{title}</h2>
    </div><button className="close-button" aria-label={t("Close")} onClick={onClose}>×</button></div>
    {(!shortNotice || (full.details_gate && !user)) && copyLink}
    <ListingLanguage translation={translation} original={showOriginal} onToggle={toggleOriginal ?? (() => setLocalOriginal(v => !v))} />
    <dl className="job-facts">
      {jobLocation(shown, language) && <><dt>{t("Location")}</dt><dd>{jobLocation(shown, language)}</dd></>}
      {pay && <><dt>{t("Salary")}</dt><dd>{pay}</dd></>}
      {shown.visa_type && <><dt>{t("Visa")}</dt><dd>{fields.visa_type ?? shown.visa_type}</dd></>}
      {!!eligibility.length && <><dt>{t("Who can apply")}</dt><dd>{eligibility.map(fact => <div key={fact}>{t(supportLabels[fact])}</div>)}</dd></>}
      {!!benefits.length && <><dt>{t("Visa and housing")}</dt><dd>{benefits.map(fact => <div key={fact}>{t(supportLabels[fact])}</div>)}</dd></>}
      {full.source && full.source !== "local" && <><dt>{t("Source")}</dt><dd><a href={full.source_url} target="_blank" rel="noopener noreferrer">{full.credit ?? full.source_name ?? full.source}{full.source_date && " · " + full.source_date}</a>{full.terms_url && <> · <a href={full.terms_url} target="_blank" rel="noopener noreferrer">{t("Usage terms")}</a></>}</dd></>}
    </dl>
    {full.locations && <details className="job-places"><summary>{t("All locations ({count})", { count: full.locations.length })}</summary>
      <ul>{full.locations.map(p => <li key={p.country + "/" + p.region}>{jobLocation({ ...shown, ...p }, language)}</li>)}</ul></details>}
    {full.details_gate && !user ? <DetailsGate job={full} text={fields.description} onAuth={setSigningIn} /> : <>
    {full.description && <p className="description">{fields.description ?? full.description}</p>}
    {(shortNotice || (publisherOnly && gated && !full.description)) && <p className="muted">{t("See the publisher’s notice for the job description.")}</p>}
    {gated ? <GatedApplication job={full} url={url} onAuth={setSigningIn} onResume={() => setResumeRevision(value => value + 1)} /> : <>
    {url && (publisherOnly || user?.role === "seeker") && <div className="job-actions">
      <a className="primary-button" href={url} target="_blank" rel="noopener noreferrer"
        onClick={event => { if (event.isTrusted) recordHanoiEvent("employer_click", source, url); }}
        onAuxClick={event => { if (event.isTrusted && event.button === 1) recordHanoiEvent("employer_click", source, url); }}>
        <span>{t("Apply on original site")}</span> <span aria-hidden="true">↗</span></a>
      {shortNotice && copyLink}
    </div>}
    {full.application_method === "direct" && (user?.role === "seeker"
      ? full.residence_required ? <ResidenceQuestion onSaved={() => setResumeRevision(value => value + 1)} /> : <DirectApplication key={`${user.id}/${full.id}`} id={full.id} company={full.company ?? t("this employer")} />
      : user && <p className="muted">{t("Applicants can apply with a job seeker account.")}</p>)}
    {full.application_method === "paused" && <p className="muted">{t("Direct applications are paused for this listing.")}</p>}
    {full.application_method === "unavailable" && <p className="muted">{t("Applications through iJobBoard are not available in your country yet.")}</p>}
    {((url && !publisherOnly) || full.application_method === "direct") && !user && <>
      <button className="primary-button" onClick={() => setSigningIn("register")}>{t("Create a free account to apply")}</button>
      <button className="text-button" onClick={() => setSigningIn("login")}>{t("Already have an account? Log in")}</button></>}
    {!url && (!full.application_method || publisherOnly) && (full.source_url
      ? <a className="secondary-button" href={full.source_url} target="_blank" rel="noopener noreferrer">{t("Find this listing on {source}", { source: full.source_name ?? full.source ?? "" })} ↗</a>
      : <p className="muted">{t("An application link is unavailable for this listing.")}</p>)}
    </>}
    </>}
  </Modal>;
}
