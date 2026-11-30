import { useContext, useState } from "react";
import { getJobById, type Job } from "../api";
import { useAuth } from "../context/auth";
import { ListingUpdates } from "../hooks/useListingUpdates";
import { useResource } from "../hooks/useResource";
import { jobLocation, jobPay } from "../data/jobs";
import { DirectApplication } from "./ApplicantAccount";
import AuthDialog from "./AuthDialog";
import Modal from "./Modal";

function applicationUrl(value?: string | null) {
  if (!value) return undefined;
  try {
    const url = new URL(value);
    if (["https:", "http:"].includes(url.protocol)) return url.href;
  } catch { /* Some older local rows have no valid application URL. */ }
}

export default function JobModal({ job, onClose }: { job: Job | null; onClose: () => void }) {
  const [signingIn, setSigningIn] = useState(false);
  const { user } = useAuth();
  const needsDetail = job != null && job.description === undefined;
  const revision = useContext(ListingUpdates);
  const detail = useResource(getJobById, needsDetail ? String(job.id) : null, revision);
  if (!job) return null;
  if (signingIn) return <AuthDialog mode="login" onClose={() => setSigningIn(false)} />;
  const full = needsDetail ? detail.data : job;
  const url = applicationUrl(full?.apply_url);
  const publisherOnly = full?.application_method === "publisher";
  const shown = full ?? job;
  const pay = jobPay(shown);
  return <Modal label={shown.title} onClose={onClose}>
    <div className="modal-heading"><div>
      {shown.company && <p className="company">{shown.company}</p>}<h2>{shown.title}</h2>
    </div><button className="close-button" aria-label="Close" onClick={onClose}>×</button></div>
    <dl className="job-facts">
      {jobLocation(shown) && <><dt>Location</dt><dd>{jobLocation(shown)}</dd></>}
      {pay && <><dt>Salary</dt><dd>{pay}</dd></>}
      {shown.visa_type && <><dt>Visa</dt><dd>{shown.visa_type}</dd></>}
      {job.source && job.source !== "local" && <><dt>Source</dt><dd><a href={job.source_url} target="_blank" rel="noopener noreferrer">{job.credit ?? job.source_name ?? job.source}{job.source_date && " · " + job.source_date}</a>{job.terms_url && <> · <a href={job.terms_url} target="_blank" rel="noopener noreferrer">Usage terms</a></>}</dd></>}
    </dl>
    {full?.locations && <details className="job-places"><summary>All {full.locations.length} locations</summary>
      <ul>{full.locations.map(p => <li key={p.country + "/" + p.region}>{jobLocation({ ...job, ...p })}</li>)}</ul></details>}
    {detail.failed ? <div role="alert"><p>Job details could not be loaded.</p>
      <button className="secondary-button" onClick={detail.retry}>Try again</button></div> :
      full === undefined ? <p role="status">Loading job details…</p> :
      full === null ? <p role="status">This listing is no longer available.</p> :
      full.description && <p className="description">{full.description}</p>}
    {url && (publisherOnly || user?.role === "seeker") && <a className="primary-button" href={url} target="_blank" rel="noopener noreferrer">Apply on original site <span aria-hidden="true">↗</span></a>}
    {full?.application_method === "direct" && (user?.role === "seeker"
      ? <DirectApplication id={full.id} company={full.company ?? "this employer"} />
      : user && <p className="muted">Applicants can apply with a job seeker account.</p>)}
    {full?.application_method === "paused" && <p className="muted">Direct applications are paused for this listing.</p>}
    {((url && !publisherOnly) || full?.application_method === "direct") && !user && <button className="primary-button" onClick={() => setSigningIn(true)}>Log in to apply</button>}
    {full && !url && (!full.application_method || publisherOnly) && (job.source_url
      ? <a className="secondary-button" href={job.source_url} target="_blank" rel="noopener noreferrer">Find this listing on {job.source_name} ↗</a>
      : <p className="muted">An application link is unavailable for this listing.</p>)}
  </Modal>;
}
