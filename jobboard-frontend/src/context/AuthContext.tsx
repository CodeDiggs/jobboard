import { useEffect, useState, type ReactNode } from "react";
import { apiRequest, ApiError } from "../api";
import { AuthContext, type Session, type User } from "./auth";

import { tokenKey as storageKey, expiredEvent } from "../market";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  useEffect(() => {
    const clear = () => setUser(null);
    window.addEventListener(expiredEvent, clear);
    return () => window.removeEventListener(expiredEvent, clear);
  }, []);
  useEffect(() => {
    const token = sessionStorage.getItem(storageKey);
    if (!token) return;
    const controller = new AbortController();
    apiRequest<{ user: User }>("/api/profile", {
      headers: { Authorization: "Bearer " + token }, signal: controller.signal,
    }).then(({ user }) => {
      if (!controller.signal.aborted && sessionStorage.getItem(storageKey) === token) setUser(user);
    }).catch(error => {
      if (error instanceof ApiError && [401, 422].includes(error.status) && sessionStorage.getItem(storageKey) === token) {
        sessionStorage.removeItem(storageKey);
      }
    });
    return () => controller.abort();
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
