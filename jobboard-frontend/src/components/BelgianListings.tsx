import { belgianDownload, type BelgianPage } from "../api";
import JobList from "./JobList";

type Props = { data?: BelgianPage; failed?: boolean; retry: () => void; selectPage: (page: number) => void };

export default function BelgianListings({ data, failed, retry, selectPage }: Props) {
  return <section className="belgian-collection" aria-labelledby="forem-heading">
    <h2 id="forem-heading" className="section-heading">Le Forem vacancies</h2>
    {failed ? <div className="notice" role="alert">The Belgian collection is temporarily unavailable.{" "}
      <button className="secondary-button" onClick={retry}>Try again</button></div> :
      !data ? <p className="muted" role="status">Loading Le Forem vacancies…</p> : <>
        <p className="collection-credit">{data.total.toLocaleString()} listings · <a href={data.source_url}
          target="_blank" rel="noopener noreferrer">Le Forem</a> · <a href={data.license} target="_blank" rel="noopener noreferrer">CC BY-SA 4.0</a>.
          {" "}Selected fields for open Belgian vacancies. <a href={belgianDownload}>Download the collection</a></p>
        <JobList jobs={data.jobs} />
        {!data.jobs.length && <p className="muted">No current Le Forem listings in this area.</p>}
        {data.pages > 1 && <nav aria-label="Le Forem listing pages" className="pagination">
          <button className="secondary-button" disabled={data.page === 1} onClick={() => selectPage(data.page - 1)}>Previous</button>
          <span>Page {data.page} of {data.pages}</span>
          <button className="secondary-button" disabled={data.page === data.pages} onClick={() => selectPage(data.page + 1)}>Next</button>
        </nav>}
      </>}
  </section>;
}
