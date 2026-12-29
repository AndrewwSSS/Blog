import { ApiError } from "../api/types";

export function describeWait(seconds: number | undefined): string {
  if (!seconds) return "Try again later.";
  if (seconds < 60) return `Try again in ${seconds} ${seconds === 1 ? "second" : "seconds"}.`;
  const minutes = Math.ceil(seconds / 60);
  return `Try again in ${minutes} ${minutes === 1 ? "minute" : "minutes"}.`;
}

/** A message for errors that any request can end with. */
export function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 429) return `Too many attempts. ${describeWait(error.retryAfter)}`;
    if (error.status === 401) return "You are logged out. Log in and try again.";
    if (error.status === 403) return "Only the author can change this post.";
  }
  return "We couldn’t reach the blog. Check your connection and try again.";
}
