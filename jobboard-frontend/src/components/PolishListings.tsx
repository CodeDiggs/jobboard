import type { getPolishPage } from "../data/polishListings";

type Props = { data?: Awaited<ReturnType<typeof getPolishPage>>; failed?: boolean;
  retry: () => void; selectPage: (page: number) => void };

export default function PolishListings({ data, failed, retry, selectPage }: Props) {
  return <section className="publisher-collection" aria-labelledby="solid-heading">
    <h2 className="section-heading" id="solid-heading">Polish workplaces on SOLID.Jobs</h2>
    {failed ? <div className="notice" role="alert"><p>SOLID.Jobs listings could not be loaded.</p>
      <button className="secondary-button" onClick={retry}>Try again</button></div>
    : !data ? <p className="muted" role="status">Loading Polish vacancies…</p>
    : <>
      <p className="collection-credit">{data.total.toLocaleString()} {data.total === 1 ? "listing" : "listings"} ·{" "}
        <a href="https://solid.jobs/" target="_blank" rel="noopener noreferrer">SOLID.Jobs</a></p>
      <p className="collection-credit">Workplaces checked against{" "}
        <a href="https://github.com/CodeDiggs/jobboard/blob/main/docs/source-coverage.md#polish-workplace-verification"
          target="_blank" rel="noopener noreferrer">Statistics Poland’s locality register</a>.</p>
      {data.verificationStatus && <p className="collection-credit">{data.verificationStatus}</p>}
      <div className="job-grid">{data.offers.map(offer => <article className="job-card" key={offer.href}>
        <p className="company">{offer.company}</p>
        <h3><a className="job-title publisher-title" href={offer.href} target="_blank" rel="noopener noreferrer">{offer.title}</a></h3>
        <p className="location">{offer.location}, Poland</p>
        <a className="detail-link" href={offer.href} target="_blank" rel="noopener noreferrer">View original listing <span aria-hidden="true">↗</span></a>
      </article>)}</div>
      {data.pages > 1 && <nav className="pagination" aria-label="SOLID.Jobs listing pages">
        <button className="secondary-button" onClick={() => selectPage(data.page - 1)} disabled={data.page === 1}>Previous</button>
        <span>Page {data.page} of {data.pages}</span>
        <button className="secondary-button" onClick={() => selectPage(data.page + 1)} disabled={data.page === data.pages}>Next</button>
      </nav>}
    </>}
  </section>;
}
