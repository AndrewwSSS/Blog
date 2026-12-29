import { createContext, type ReactNode, use, useEffect, useState } from "react";
import { api } from "./api";
import type { User } from "./api/types";

interface Session {
  /** undefined while the session is still loading. */
  user: User | null | undefined;
  setUser: (user: User | null) => void;
}

const SessionContext = createContext<Session | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>();

  useEffect(() => {
    api.currentUser().then(setUser, () => setUser(null));
  }, []);

  return <SessionContext value={{ user, setUser }}>{children}</SessionContext>;
}

export function useSession(): Session {
  const session = use(SessionContext);
  if (!session) throw new Error("useSession needs a SessionProvider");
  return session;
}
