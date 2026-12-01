import { useEffect, useRef, useState } from "react";

type Theme = "light" | "dark";
const storageKey = "ijoboard.theme";

function applyTheme(theme: Theme) {
  const root = document.documentElement;
  root.dataset.theme = theme;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content",
    getComputedStyle(root).getPropertyValue("--bg").trim());
}

export default function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(() =>
    document.documentElement.dataset.theme === "dark" ? "dark" : "light");
  const preference = useRef<Theme | null>(null);

  useEffect(() => {
    const system = window.matchMedia("(prefers-color-scheme: dark)");
    function sync() {
      const next = preference.current ?? (system.matches ? "dark" : "light");
      applyTheme(next);
      setTheme(next);
    }
    function readChoice() {
      try {
        const saved = localStorage.getItem(storageKey);
        preference.current = saved === "light" || saved === "dark" ? saved : null;
      } catch { /* Keep the choice for this tab when storage is unavailable. */ }
      sync();
    }
    function storageChanged(event: StorageEvent) {
      if (event.key === storageKey || event.key === null) readChoice();
    }
    readChoice();
    system.addEventListener("change", sync);
    window.addEventListener("storage", storageChanged);
    return () => {
      system.removeEventListener("change", sync);
      window.removeEventListener("storage", storageChanged);
    };
  }, []);

  const next = theme === "dark" ? "light" : "dark";
  const label = "Switch to " + next + " mode";
  function switchTheme() {
    preference.current = next;
    try { localStorage.setItem(storageKey, next); } catch { /* The tab still switches immediately. */ }
    applyTheme(next);
    setTheme(next);
  }
  return <button type="button" className="theme-toggle" onClick={switchTheme} aria-label={label} title={label}>
    <span className="theme-symbol" aria-hidden="true">{next === "light" ? "☀︎" : "☾"}</span>
    <span className="theme-label">{next === "light" ? "Light mode" : "Dark mode"}</span>
  </button>;
}
