import { useEffect, useState, type ReactNode } from "react";
import { languageCookie, LocaleContext, preferredLanguage, translate, type Language } from "./locale";

export default function LocaleProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState(preferredLanguage);
  function chooseLanguage(value: Language) {
    setLanguage(value);
    try {
      document.cookie = languageCookie + "=" + value + "; Path=/; Max-Age=31536000; SameSite=Lax" +
        (location.protocol === "https:" ? "; Secure" : "");
    } catch { /* Still applies for the duration of this visit. */ }
  }
  useEffect(() => {
    document.documentElement.lang = language;
    document.title = translate(language, "International Job Board") + " | CodeDiggs";
    document.querySelector('meta[name="description"]')?.setAttribute("content",
      translate(language, "Find job openings by country, territory, or region."));
  }, [language]);
  return <LocaleContext.Provider value={{ language, chooseLanguage }}>{children}</LocaleContext.Provider>;
}
