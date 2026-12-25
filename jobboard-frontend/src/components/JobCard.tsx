import { useListingTranslation } from "../hooks/useListingTranslation";
import { useState } from "react";
import ListingLanguage from "./ListingLanguage";
import { useLocale } from "../i18n/locale";
import type { Job } from "../api";
import { isEligibilityFact, supportLabels } from "../data/browseFilters";
import { jobPay, jobLocation } from "../data/jobs";

export default function JobCard({ job, onOpen, original, toggleOriginal }: { job: Job; onOpen?: (job: Job) => void; original?: boolean; toggleOriginal?: () => void }) {
  const { t, language } = useLocale();
  const [localOriginal, setLocalOriginal] = useState(false);
  const showOriginal = original ?? localOriginal;
  const { element, translation } = useListingTranslation(job, language);
  const fields = showOriginal ? {} : translation?.fields ?? {};
  const pay = fields.salary_text ?? jobPay(job, language);
  const open = () => onOpen?.({ ...job, translation });
  return <article ref={element} className={"job-card" + (job.placement_plan && job.placement_plan !== "standard" ? " featured-card" : "")}>
    {job.placement_plan && <p className="featured-label">{t(job.placement_plan === "standard" ? "Employer listing" : "Sponsored · Featured job")}</p>}
    {job.company && <p className="company">{job.company}</p>}
    <h3><button className="job-title" onClick={open}>{fields.title ?? job.title}</button></h3>
    <p className="location">{jobLocation(job, language)}</p>
    {pay && <p className="pay">{pay}</p>}
    {!!job.support_facts?.length && <ul className="support-facts">{job.support_facts.map(fact => <li key={fact} className={isEligibilityFact(fact) ? "eligibility-fact" : undefined}>{t(supportLabels[fact])}</li>)}</ul>}
    {job.credit && <p className="source-credit"><a href={job.source_url} target="_blank" rel="noopener noreferrer">{job.credit}{job.source_date && " · " + job.source_date}</a>
      {job.terms_url && <> · <a href={job.terms_url} target="_blank" rel="noopener noreferrer">{t("Usage terms")}</a></>}</p>}
    <ListingLanguage translation={translation} original={showOriginal} onToggle={toggleOriginal ?? (() => setLocalOriginal(v => !v))} />
    <button className="detail-link" onClick={open}>{t("View details")} <span aria-hidden="true">→</span></button>
  </article>;
}
