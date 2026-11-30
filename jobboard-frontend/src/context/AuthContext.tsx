import { useEffect, useState, type ReactNode } from "react";
import { apiRequest, ApiError } from "../api";
import { AuthContext, type Session, type User } from "./auth";

const storageKey = "codediggs.jobboard.token";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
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
    sessionStorage.removeItem(storageKey);
    setUser(null);
  }
  return <AuthContext.Provider value={{ user, signIn, logout }}>{children}</AuthContext.Provider>;
}
