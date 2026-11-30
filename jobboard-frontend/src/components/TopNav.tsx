import { useState } from "react";
import { useAuth } from "../context/auth";
import { useBackendStatus } from "../hooks/useBackendStatus";
import AuthDialog, { type AuthMode } from "./AuthDialog";

export default function TopNav({ onHome, onEmployers, onAccount }: { onHome: () => void; onEmployers: () => void; onAccount: () => void }) {
  const { user, logout } = useAuth();
  const online = useBackendStatus();
  const [auth, setAuth] = useState<AuthMode | null>(null);
  const status = online === null ? "Connecting" : online ? "Service online" : "Service offline";
  return <header className="workspace-header">
    <div className="brand">
      <a className="wordmark" href="https://codediggs.com/">CodeDiggs</a>
      <span className="brand-divider" aria-hidden="true" />
      <button className="product-name" onClick={onHome}>Job Board</button>
    </div>
    <div className="header-actions">
      <span className="connection" title={status}><i data-online={online} />{status}</span>
      <button className="text-button employer-link" onClick={onEmployers}>For employers</button>
      {user ? <>
        <button className="text-button" onClick={onAccount}>My account</button>
        <button className="secondary-button" onClick={logout}>Log out</button>
      </> : <>
        <button className="text-button" onClick={() => setAuth("login")}>Log in</button>
        <button className="primary-button" onClick={() => setAuth("register")}>Register</button>
      </>}
    </div>
    {auth && <AuthDialog mode={auth} onClose={() => setAuth(null)} />}
  </header>;
}
