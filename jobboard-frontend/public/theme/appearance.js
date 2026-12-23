// Apply the system scheme before first paint. Only a verified account can use a saved choice.
(() => {
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  const systemOnly = document.currentScript.hasAttribute("data-system-only");
  const boardApp = document.currentScript.hasAttribute("data-board-app");
  let accountKey = null;
  let choice = "system";
  let expiryTimer;
  let revision = 0;

  function apply() {
    const root = document.documentElement;
    root.dataset.appearance = choice;
    root.dataset.theme = choice === "system" ? (system.matches ? "dark" : "light") : choice;
    root.toggleAttribute("data-account-appearance", accountKey !== null);
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = getComputedStyle(root).getPropertyValue("--bg").trim();
    const select = document.querySelector("select[data-appearance-choice]");
    if (select) select.value = choice;
  }

  function readChoice() {
    if (accountKey) {
      try {
        const saved = localStorage.getItem(accountKey);
        choice = saved === "light" || saved === "dark" ? saved : "system";
      } catch { /* Keep this tab’s selection when storage is unavailable. */ }
    }
    apply();
  }

  function sessionToken() {
    try { return sessionStorage.getItem("codediggs.jobboard.token"); } catch { return null; }
  }

  function setAccount(id, token) {
    ++revision;
    clearTimeout(expiryTimer);
    let nextKey = null;
    // The server supplies the identity. The verified token's expiry only bounds its display preference.
    if (Number.isSafeInteger(id) && id > 0 && token) {
      try {
        const payload = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
        const remaining = JSON.parse(atob(payload)).exp * 1000 - Date.now();
        if (Number.isFinite(remaining) && remaining > 0) {
          nextKey = "ijoboard.theme.account." + id;
          expiryTimer = setTimeout(() => setAccount(null), remaining);
        }
      } catch { /* A session without a known expiry uses system appearance. */ }
    }
    if (nextKey !== accountKey) choice = "system";
    accountKey = nextKey;
    readChoice();
  }

  async function verifyPageAccount() {
    setAccount(null);
    const token = sessionToken();
    if (systemOnly || !token) return;
    const requestRevision = revision;
    try {
      const response = await fetch("/api/profile", {
        cache: "no-store", redirect: "error", headers: { Authorization: "Bearer " + token },
      });
      if (!response.ok) return;
      const { user } = await response.json();
      if (requestRevision === revision && token === sessionToken()) setAccount(user?.id, token);
    } catch { /* The page stays on system appearance until its account is verified. */ }
  }

  // The main app already verifies its login and restored session. Standalone pages use the same profile endpoint.
  window.addEventListener("jobboard-appearance-account", event => setAccount(event.detail, sessionToken()));
  window.addEventListener("jobboard-session-expired", () => setAccount(null));
  window.addEventListener("pagehide", () => setAccount(null));
  window.addEventListener("pageshow", event => {
    if (!boardApp || event.persisted) void verifyPageAccount();
  });
  function recheckAvailableSession() {
    if (!document.hidden && !systemOnly && sessionToken()) void verifyPageAccount();
  }
  document.addEventListener("visibilitychange", recheckAvailableSession);
  window.addEventListener("online", recheckAvailableSession);
  document.addEventListener("change", event => {
    const select = event.target;
    if (!accountKey || !(select instanceof HTMLSelectElement) || !select.matches("[data-appearance-choice]")) return;
    choice = select.value === "light" || select.value === "dark" ? select.value : "system";
    try {
      if (choice === "system") localStorage.removeItem(accountKey);
      else localStorage.setItem(accountKey, choice);
    } catch { /* The setting still applies for this tab. */ }
    apply();
  });
  window.addEventListener("storage", event => {
    if (accountKey && (event.key === accountKey || event.key === null)) readChoice();
  });
  system.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", apply);
  apply();
})();
