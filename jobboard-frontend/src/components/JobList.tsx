import { useState } from "react";
import type { Job } from "../api";
import JobCard from "./JobCard";
import JobModal from "./JobModal";

export default function JobList({ jobs }: { jobs: Job[] }) {
  const [selected, setSelected] = useState<Job | null>(null);
  return <>
    <div className="job-grid">{jobs.map(job => <JobCard key={job.id} job={job} onOpen={setSelected} />)}</div>
    {selected && <JobModal job={selected} onClose={() => setSelected(null)} />}
  </>;
}
