import React from "react";
import ReactDOM from "react-dom/client";
import "./index.css";
import { AuthProvider } from "./context/AuthContext";
import App from "./App";
import LocaleProvider from "./i18n/LocaleProvider";

function start() {
  // Guests browse freely. The Terms of Use are accepted at signup.
  ReactDOM.createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <LocaleProvider>
        <AuthProvider><App /></AuthProvider>
      </LocaleProvider>
    </React.StrictMode>
  );
}

start();
