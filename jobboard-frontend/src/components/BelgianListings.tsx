import { useLocale } from "../i18n/locale";
import { belgianDownload, type BelgianPage } from "../api";
import JobList, { type JobActions } from "./JobList";

type Props = { actions: JobActions; data?: BelgianPage; failed?: boolean; retry: () => void; selectPage: (page: number) => void };

export default function BelgianListings({ actions, data, failed, retry, selectPage }: Props) {
  const { t, listings } = useLocale();
  return <section className="belgian-collection" aria-labelledby="forem-heading">
    <h2 id="forem-heading" className="section-heading">{t("Le Forem vacancies")}</h2>
    {failed ? <div className="notice" role="alert">{t("The Belgian collection is temporarily unavailable.")}{" "}
      <button className="secondary-button" onClick={retry}>{t("Try again")}</button></div> :
      !data ? <p className="muted" role="status">{t("Loading Le Forem vacancies…")}</p> : <>
        <p className="collection-credit">{listings(data.total)} · <a href={data.source_url}
          target="_blank" rel="noopener noreferrer">Le Forem</a> · <a href={data.license} target="_blank" rel="noopener noreferrer">CC BY-SA 4.0</a>.
          {" "}{t("Selected fields for open Belgian vacancies.")} <a href={belgianDownload}>{t("Download the collection")}</a></p>
        <JobList jobs={data.jobs} actions={actions} />
        {!data.jobs.length && <p className="muted">{t("No current Le Forem listings in this area.")}</p>}
        {data.pages > 1 && <nav aria-label={t("Le Forem listing pages")} className="pagination">
          <button className="secondary-button" disabled={data.page === 1} onClick={() => selectPage(data.page - 1)}>{t("Previous")}</button>
          <span>{t("Page {page} of {pages}", { page: data.page, pages: data.pages })}</span>
          <button className="secondary-button" disabled={data.page === data.pages} onClick={() => selectPage(data.page + 1)}>{t("Next")}</button>
        </nav>}
      </>}
  </section>;
}
