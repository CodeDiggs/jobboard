import { languages, useLocale, type LanguageChoice } from "../i18n/locale";
import { useState } from "react";
import visaUI from "../i18n/visa_ui.json";
import faqLabels from "../i18n/faq_labels.json";
import { useAuth } from "../context/auth";
import AuthDialog, { type AuthMode } from "./AuthDialog";
import ThemeToggle from "./ThemeToggle";

export default function TopNav({ onHome, onEmployers, onAccount, online, streaming, publicPreview }: {
  onHome: () => void; onEmployers: () => void; onAccount: () => void; online: boolean | null; streaming: boolean; publicPreview: boolean | null;
}) {
  const { choice, automatic, chooseLanguage, t, language } = useLocale();
  const { user, logout } = useAuth();
  const [auth, setAuth] = useState<AuthMode | null>(null);
  const status = t(online === false ? "Service offline" : streaming ? "Live updates" : online ? "Service online" : "Connecting");
  return <header className="workspace-header">
    <div className="brand">
      <a className="wordmark" href="https://codediggs.com/">CodeDiggs</a>
      <span className="brand-divider" aria-hidden="true" />
      <button className="product-name" onClick={onHome}>{t("Job Board")}</button>
    </div>
    <div className="header-actions">
      <span className="connection" title={status}><i data-online={online} />{status}</span>
      <select className="theme-choice language-choice" aria-label={t("Reading language")} title={t("Reading language")}
        value={choice} onChange={event => chooseLanguage(event.target.value as LanguageChoice)}>
        <option value="auto">{t("Automatic ({name})", { name: languages[automatic] })}</option>
        {Object.entries(languages).map(([code, name]) => <option key={code} value={code} lang={code}>{name}</option>)}
      </select>
      <ThemeToggle />
      <a className="text-button" href="/boards/visas">{visaUI[language].directory}</a>
      <a className="text-button" href="/faq">{faqLabels[language]}</a>
      <button className="text-button employer-link" onClick={onEmployers}>{t("For employers")}</button>
      {publicPreview === false && (user ? <>
        <button className="text-button" onClick={onAccount}>{t("My account")}</button>
        <button className="secondary-button" onClick={logout}>{t("Log out")}</button>
      </> : <>
        <button className="text-button" onClick={() => setAuth("login")}>{t("Log in")}</button>
        <button className="primary-button" onClick={() => setAuth("register")}>{t("Register")}</button>
      </>)}
    </div>
    {auth && <AuthDialog mode={auth} onClose={() => setAuth(null)} />}
  </header>;
}
