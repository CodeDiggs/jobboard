import { useLocale } from "../i18n/locale";
export default function ThemeToggle() {
  const { t } = useLocale();
  return <select className="theme-choice" aria-label={t("Color theme")} title={t("Color theme")} data-appearance-choice
    defaultValue={document.documentElement.dataset.appearance ?? "system"}>
    <option value="system">{t("System")}</option>
    <option value="light">{t("Light")}</option>
    <option value="dark">{t("Dark")}</option>
  </select>;
}
