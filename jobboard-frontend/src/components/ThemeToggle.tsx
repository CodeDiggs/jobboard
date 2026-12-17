import { useLocale } from "../i18n/locale";

export default function ThemeToggle() {
  const { t } = useLocale();
  return <section className="market-panel account-appearance" aria-labelledby="account-theme-heading">
    <h2 id="account-theme-heading"><label htmlFor="account-theme">{t("Color theme")}</label></h2>
    <select id="account-theme" className="theme-choice" data-appearance-choice
      defaultValue={document.documentElement.dataset.appearance ?? "system"}>
      <option value="system">{t("System")}</option>
      <option value="light">{t("Light")}</option>
      <option value="dark">{t("Dark")}</option>
    </select>
  </section>;
}
