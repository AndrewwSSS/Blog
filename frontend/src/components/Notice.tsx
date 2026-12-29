import type { ReactNode } from "react";
import { ApiError } from "../api/types";
import { describeError } from "../forms/errors";

/** One envelope with a message: empty lists, missing pages and errors. */
export function Notice({ mark, title, children, main = false }: { mark?: string; title: string; children: ReactNode; main?: boolean }) {
  const Heading = main ? "h1" : "h2";
  return (
    <div className="notice">
      {mark && <p className="rts">{mark}</p>}
      <Heading>{title}</Heading>
      {children}
    </div>
  );
}

export function FormFailure({ children }: { children: ReactNode }) {
  return <div role="alert">{children && <p className="failure">{children}</p>}</div>;
}

export function Loading() {
  return <p className="loading" role="status">Loading…</p>;
}

export function LoadError({ error }: { error: unknown }) {
  const limited = error instanceof ApiError && error.status === 429;
  return (
    <Notice main title={limited ? "Slow down a little" : "This page didn’t arrive"}>
      <p>{describeError(error)}</p>
    </Notice>
  );
}
