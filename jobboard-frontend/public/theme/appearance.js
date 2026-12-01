// Both the React app and the publisher's standalone listing pages use this preference.
(() => {
  const key = "ijoboard.theme";
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  let choice = "system";

  function apply() {
    const root = document.documentElement;
    const theme = choice === "system" ? (system.matches ? "dark" : "light") : choice;
    root.dataset.appearance = choice;
    root.dataset.theme = theme;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = getComputedStyle(root).getPropertyValue("--bg").trim();
    for (const select of document.querySelectorAll("select[data-appearance-choice]")) {
      select.value = choice;
    }
  }

  function read() {
    try {
      const saved = localStorage.getItem(key);
      choice = saved === "light" || saved === "dark" ? saved : "system";
    } catch { /* Keep the current tab's preference if storage is unavailable. */ }
    apply();
  }

  document.addEventListener("change", (event) => {
    const select = event.target;
    if (!(select instanceof HTMLSelectElement) || !select.hasAttribute("data-appearance-choice")) return;
    choice = select.value;
    try {
      if (choice === "system") localStorage.removeItem(key);
      else localStorage.setItem(key, choice);
    } catch { /* The selection still applies in this tab. */ }
    apply();
  });
  window.addEventListener("storage", (event) => {
    if (event.key === key || event.key === null) read();
  });
  window.addEventListener("pageshow", read);
  system.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", apply);
  read();
})();
