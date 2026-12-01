import type { Job } from "../api";
import { jobPay, jobLocation } from "../data/jobs";

export default function JobCard({ job, onOpen }: { job: Job; onOpen?: (job: Job) => void }) {
  const pay = jobPay(job);
  return <article className={"job-card" + (job.placement_plan && job.placement_plan !== "standard" ? " featured-card" : "")}>
    {job.placement_plan && <p className="featured-label">{job.placement_plan === "standard" ? "Employer listing" : "Sponsored · Featured job"}</p>}
    {job.company && <p className="company">{job.company}</p>}
    <h3><button className="job-title" onClick={() => onOpen?.(job)}>{job.title}</button></h3>
    <p className="location">{jobLocation(job)}</p>
    {pay && <p className="pay">{pay}</p>}
    {job.credit && <p className="source-credit"><a href={job.source_url} target="_blank" rel="noopener noreferrer">{job.credit}{job.source_date && " · " + job.source_date}</a>
      {job.terms_url && <> · <a href={job.terms_url} target="_blank" rel="noopener noreferrer">Usage terms</a></>}</p>}
    <button className="detail-link" onClick={() => onOpen?.(job)}>View details <span aria-hidden="true">→</span></button>
  </article>;
}
