import { createContext, useContext } from "react";

export type User = { id: number; email: string; role: "seeker" | "employer" | "admin" };
export type Session = { access_token: string; user: User };
export const AuthContext = createContext<{
  user: User | null;
  signIn: (session: Session) => void;
  logout: () => void;
} | null>(null);

export function useAuth() {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("Missing AuthProvider");
  return auth;
}
