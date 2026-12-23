import type { Job } from "../api";
import JobCard from "./JobCard";

export type JobActions = {
  open: (job: Job) => void;
  controls: (id: string) => { original: boolean; toggleOriginal: () => void };
};

export default function JobList({ jobs, actions }: { jobs: Job[]; actions: JobActions }) {
  return <div className="job-grid">{jobs.map(job =>
    <JobCard key={job.id} job={job} {...actions.controls(String(job.id))} onOpen={actions.open} />)}</div>;
}
