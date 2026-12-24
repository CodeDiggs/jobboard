import type { Translation } from "../api";
import { useLocale } from "../i18n/locale";

export default function ListingLanguage({ translation, original, onToggle }: {
  translation?: Translation; original: boolean; onToggle: () => void;
}) {
  const { t, language } = useLocale();
  if (!translation || translation.language !== language) return null;
  const changed = Object.keys(translation.fields).length > 0;
  if (!changed && translation.complete) return null;
  let label = t("Translation unavailable · original text");
  if (changed) {
    if (original) label = t("Original text");
    else if (!translation.complete) {
      label = t("Partially translated");
      if (translation.missing?.length) {
        const names = { title: t("Job title"), description: t("Job description"), salary_text: t("Salary"), visa_type: t("Visa") };
        const fields = new Intl.ListFormat(language).format(translation.missing.map(key => names[key]));
        label += " · " + t("Contains original wording ({fields})", { fields });
      }
    }
    else label = translation.reviewed ? t("Translated and checked by AI") : t("Machine translation");
  }
  return <div className="listing-language">
    <small>{label}</small>
    {changed && <button type="button" className="detail-link" aria-pressed={original} onClick={onToggle}>
      {original ? t("Show translation") : t("Show original")}
    </button>}
  </div>;
}
