import { useState } from "react";
import type { Job } from "../api";
import { useLocale } from "../i18n/locale";
import JobCard from "./JobCard";
import JobModal from "./JobModal";

export default function JobList({ jobs }: { jobs: Job[] }) {
  const { language } = useLocale();
  const [openedCard, setOpenedCard] = useState<Job | null>(null);
  const [originals, setOriginals] = useState<Set<string>>(() => new Set());
  const selected = jobs.find(job => job.id === openedCard?.id);
  function controls(job: Job) {
    const key = language + "/" + job.id;
    return { original: originals.has(key), toggleOriginal: () => setOriginals(previous => {
      const next = new Set(previous);
      if (next.has(key)) next.delete(key); else next.add(key);
      return next;
    }) };
  }
  return <>
    <div className="job-grid">{jobs.map(job => <JobCard key={job.id} job={job} {...controls(job)} onOpen={setOpenedCard} />)}</div>
    {selected && openedCard && <JobModal job={selected} openedCard={openedCard} {...controls(selected)} onClose={() => setOpenedCard(null)} />}
  </>;
}
