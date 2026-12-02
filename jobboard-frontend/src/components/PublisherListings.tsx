import { useSyncExternalStore } from "react";
import { widgetUrl, type PublisherCollection } from "../data/publisherWidget";
import { useLocale } from "../i18n/locale";

function watchTheme(update: () => void) {
  const observer = new MutationObserver(update);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  return () => observer.disconnect();
}

function readTheme() {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export default function PublisherListings({ board }: { board: PublisherCollection }) {
  const { t, language } = useLocale();
  const theme = useSyncExternalStore(watchTheme, readTheme);
  // Humanitaires Jobs renders listings by fetching its own data inside the cross-origin frame.
  const sandbox = board.publisher === "Humanitaires Jobs"
    ? "allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox"
    : "allow-popups allow-popups-to-escape-sandbox";
  return <section className="publisher-collection" aria-labelledby="publisher-collection-heading">
    <h2 id="publisher-collection-heading" className="section-heading">{board.name}</h2>
    <iframe className="publisher-widget" title={board.name}
      src={widgetUrl(board, theme, language)}
      width="100%" height={board.publisher === "Jobee" ? 560 : 450} loading="lazy"
      sandbox={sandbox}
      referrerPolicy="strict-origin-when-cross-origin" />
    <p className="collection-credit"><a href={board.url} target="_blank" rel="noopener noreferrer">
      {t("Source")} · {board.name} <span aria-hidden="true">↗</span></a></p>
  </section>;
}
