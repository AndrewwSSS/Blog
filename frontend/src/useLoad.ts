import { useEffect, useState } from "react";

interface State<T> {
  key: string;
  data?: T;
  error?: unknown;
}

/** Loads data again when `key` changes and ignores answers that arrive for an older key. */
export function useLoad<T>(key: string, load: () => Promise<T>): Omit<State<T>, "key"> {
  const [state, setState] = useState<State<T>>({ key });

  useEffect(() => {
    let current = true;
    load().then(
      (data) => current && setState({ key, data }),
      (error: unknown) => current && setState({ key, error }),
    );
    return () => {
      current = false;
    };
    // `load` is a new function on every render; `key` says when it asks for something else.
  }, [key]);

  return state.key === key ? state : {};
}
