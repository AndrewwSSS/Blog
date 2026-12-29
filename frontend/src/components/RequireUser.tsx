import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router";
import type { User } from "../api/types";
import { useSession } from "../session";
import { Loading } from "./Notice";

export function RequireUser({ children }: { children: (user: User) => ReactNode }) {
  const { user } = useSession();
  const { pathname } = useLocation();
  if (user === undefined) return <Loading />;
  if (user === null) return <Navigate to="/login" replace state={{ from: pathname }} />;
  return children(user);
}
