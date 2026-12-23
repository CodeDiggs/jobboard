import { useEffect, useLayoutEffect, useState, type ReactNode } from "react";
import { apiRequest, ApiError, gatewayReadDelay } from "../api";
import { AuthContext, type Session, type User } from "./auth";

import { tokenKey as storageKey, expiredEvent } from "../market";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  useLayoutEffect(() => {
    window.dispatchEvent(new CustomEvent("jobboard-appearance-account", { detail: user?.id ?? null }));
  }, [user]);
  useEffect(() => {
    const clear = () => setUser(null);
    window.addEventListener(expiredEvent, clear);
    return () => window.removeEventListener(expiredEvent, clear);
  }, []);
  useEffect(() => {
    const token = sessionStorage.getItem(storageKey);
    if (!token) return;
    const controller = new AbortController();
    const current = () => !controller.signal.aborted && sessionStorage.getItem(storageKey) === token;
    let timer: number | undefined;
    let retries = 0;
    async function restore() {
      if (!current()) return;
      try {
        const { user } = await apiRequest<{ user: User }>("/api/profile", {
          headers: { Authorization: "Bearer " + token }, signal: controller.signal, cache: "no-store",
        });
        if (current()) setUser(user);
      } catch (error) {
        if (!current()) return;
        if (error instanceof ApiError && [401, 422].includes(error.status)) {
          sessionStorage.removeItem(storageKey);
          return;
        }
        const delay = gatewayReadDelay(error, retries++);
        if (delay !== undefined) timer = window.setTimeout(restore, delay);
      }
    }
    void restore();
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, []);

  function signIn(session: Session) {
    sessionStorage.setItem(storageKey, session.access_token);
    setUser(session.user);
  }
  function logout() {
    const token = sessionStorage.getItem(storageKey);
    sessionStorage.removeItem(storageKey);
    setUser(null);
    if (token) void apiRequest("/api/logout", {
      method: "POST", headers: { Authorization: "Bearer " + token }, keepalive: true,
    }).catch(() => { /* The browser session has already ended. */ });
  }
  return <AuthContext.Provider value={{ user, signIn, logout }}>{children}</AuthContext.Provider>;
}
