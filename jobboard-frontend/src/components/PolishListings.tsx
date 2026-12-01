import { useListingTranslation } from "../hooks/useListingTranslation";
import { useState } from "react";
import ListingLanguage from "./ListingLanguage";
import { useLocale } from "../i18n/locale";
import { countryName } from "../data/locations";
import type { getPolishPage } from "../data/polishListings";

type Props = { data?: Awaited<ReturnType<typeof getPolishPage>>; failed?: boolean;
  retry: () => void; selectPage: (page: number) => void };

function PolishCard({ offer }: { offer: Awaited<ReturnType<typeof getPolishPage>>["offers"][number] }) {
  const { t, language } = useLocale();
  const [original, setOriginal] = useState(false);
  const { element, translation } = useListingTranslation(offer, language);
  return <article ref={element} className="job-card">
    <p className="company">{offer.company}</p>
    <h3><a className="job-title publisher-title" href={offer.href} target="_blank" rel="noopener noreferrer">
      {original ? offer.title : translation?.fields.title ?? offer.title}</a></h3>
    <p className="location">{offer.location}, {countryName("Poland", "PL", language)}</p>
    <ListingLanguage translation={translation} original={original} onToggle={() => setOriginal(v => !v)} />
    <a className="detail-link" href={offer.href} target="_blank" rel="noopener noreferrer">{t("View original listing")} <span aria-hidden="true">↗</span></a>
  </article>;
}

export default function PolishListings({ data, failed, retry, selectPage }: Props) {
  const { t, listings, language } = useLocale();
  return <section className="publisher-collection" aria-labelledby="solid-heading">
    <h2 className="section-heading" id="solid-heading">{t("Polish workplaces on SOLID.Jobs")}</h2>
    {failed ? <div className="notice" role="alert"><p>{t("SOLID.Jobs listings could not be loaded.")}</p>
      <button className="secondary-button" onClick={retry}>{t("Try again")}</button></div>
    : !data ? <p className="muted" role="status">{t("Loading Polish vacancies…")}</p>
    : <>
      <p className="collection-credit">{listings(data.total)} ·{" "}
        <a href="https://solid.jobs/" target="_blank" rel="noopener noreferrer">SOLID.Jobs</a></p>
      <p className="collection-credit"><a href="https://github.com/CodeDiggs/jobboard/blob/main/docs/source-coverage.md#polish-workplace-verification"
          target="_blank" rel="noopener noreferrer">{t("Workplaces verified using Statistics Poland’s locality register.")}</a></p>
      {data.pending > 0 && <p className="collection-credit">{t(data.pending === 1 ? "Checking workplace locations for {count} more offer." : "Checking workplace locations for {count} more offers.", { count: data.pending })}</p>}
      <div className="job-grid">{data.offers.map(offer => <PolishCard key={language + offer.href} offer={offer} />)}</div>
      {data.pages > 1 && <nav className="pagination" aria-label={t("SOLID.Jobs listing pages")}>
        <button className="secondary-button" onClick={() => selectPage(data.page - 1)} disabled={data.page === 1}>{t("Previous")}</button>
        <span>{t("Page {page} of {pages}", { page: data.page, pages: data.pages })}</span>
        <button className="secondary-button" onClick={() => selectPage(data.page + 1)} disabled={data.page === data.pages}>{t("Next")}</button>
      </nav>}
    </>}
  </section>;
}
