import { useSyncExternalStore } from "react";
import { useLocale } from "../i18n/locale";

function watchTheme(update: () => void) {
  const observer = new MutationObserver(update);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  return () => observer.disconnect();
}

function readTheme() {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export default function UnvacanciesListings({ board }: { board: { name: string; url: string } }) {
  const { t } = useLocale();
  const theme = useSyncExternalStore(watchTheme, readTheme);
  const location = board.url.slice(board.url.lastIndexOf("/") + 1);
  return <section className="publisher-collection" aria-labelledby="unvacancies-heading">
    <h2 id="unvacancies-heading" className="section-heading">{board.name}</h2>
    <iframe className="publisher-widget" title={board.name}
      src={`https://unvacancies.org/embed/jobs/limit/5/location/${location}/ref/ijobboard/theme/${theme}`}
      width="100%" height="440" loading="lazy" sandbox="allow-popups allow-popups-to-escape-sandbox"
      referrerPolicy="strict-origin-when-cross-origin" />
    <p className="collection-credit"><a href={board.url} target="_blank" rel="noopener noreferrer">
      {t("Source")} · {board.name} <span aria-hidden="true">↗</span></a></p>
  </section>;
}
