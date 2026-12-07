import React from "react";
import ReactDOM from "react-dom/client";
import "./index.css";
import { AuthProvider } from "./context/AuthContext";
import App from "./App";
import LocaleProvider from "./i18n/LocaleProvider";

async function start() {
  // The hosted server checks navigation. Vite serves its own HTML in development.
  if (import.meta.env.DEV) {
    const response = await fetch("/agreement/status", { cache: "no-store" });
    if (!response.ok || !(await response.json()).accepted) {
      window.location.replace("/agreement?" + new URLSearchParams({ next: location.pathname + location.search }));
      return;
    }
  }
  ReactDOM.createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <LocaleProvider>
        <AuthProvider><App /></AuthProvider>
      </LocaleProvider>
    </React.StrictMode>
  );
}

void start();
