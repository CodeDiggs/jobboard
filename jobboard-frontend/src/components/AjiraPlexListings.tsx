import { countryName } from "../data/locations";
import { useLocale } from "../i18n/locale";

export default function AjiraPlexListings() {
  const { t, language } = useLocale();
  const title = t("Jobs in {place}", { place: countryName("Kenya", "KE", language) });
  const query = new URLSearchParams({ country: "KE", limit: "5", page: "1", title, theme: "teal", partner: "ijoboard" });
  return <section className="publisher-collection" aria-labelledby="ajiraplex-heading">
    <h2 id="ajiraplex-heading" className="section-heading">{t("Jobs from AjiraPlex")}</h2>
    <iframe className="ajiraplex-widget" title={t("Kenyan vacancies hosted by AjiraPlex")}
      src={"https://www.ajiraplex.com/partners/jobs/widget?" + query}
      width="100%" height="520" loading="lazy" referrerPolicy="strict-origin-when-cross-origin" />
    <p className="collection-credit"><a href="https://www.ajiraplex.com/jobs/kenya" target="_blank" rel="noopener noreferrer">
      {t("Browse all Kenya jobs on AjiraPlex")}</a></p>
  </section>;
}
