import { useState } from "react";
import { useLocale } from "../i18n/locale";
import { MAX_SEARCH } from "../data/browseFilters";

// Search by job title or employer. The words go to the job list request only; nothing is stored.
export default function JobSearch({ value, onSearch }: { value: string; onSearch: (q: string) => void }) {
  const { t } = useLocale();
  const [draft, setDraft] = useState(value);
  return <form className="job-search" role="search" onSubmit={event => { event.preventDefault(); onSearch(draft.replace(/\s+/g, " ").trim()); }}>
    <label htmlFor="job-search-input">{t("Search jobs by title or employer")}</label>
    <div><input id="job-search-input" type="search" maxLength={MAX_SEARCH} autoComplete="off" value={draft}
      onChange={event => setDraft(event.target.value)} />
    <button type="submit" className="primary-button">{t("Search")}</button></div>
  </form>;
}
