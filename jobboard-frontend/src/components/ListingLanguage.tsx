import type { Translation } from "../api";
import { useLocale } from "../i18n/locale";

export default function ListingLanguage({ translation, original, onToggle }: {
  translation?: Translation; original: boolean; onToggle: () => void;
}) {
  const { t, language } = useLocale();
  if (!translation || translation.language !== language) return null;
  const changed = Object.keys(translation.fields).length > 0;
  if (!changed && translation.complete) return null;
  return <div className="listing-language">
    <small>{original && changed ? t("Original text") : !translation.complete && changed
      ? t("Partially translated") : changed ? t("Machine translation") : t("Translation unavailable · original text")}</small>
    {changed && <button type="button" className="detail-link" aria-pressed={original} onClick={onToggle}>
      {original ? t("Show translation") : t("Show original")}
    </button>}
  </div>;
}
