import { type SubmitEvent, useState } from "react";
import { describeError } from "./errors";

type Errors = Record<string, string | undefined>;

interface Options {
  validate: (values: Record<string, string>) => Errors;
  submit: (values: Record<string, string>) => Promise<void>;
  /** Turns a failed request into a message; undefined falls back to a general one. */
  explain?: (error: unknown) => string | undefined;
}

export function useForm({ validate, submit, explain }: Options) {
  const [errors, setErrors] = useState<Errors>({});
  const [failure, setFailure] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const values = Object.fromEntries([...new FormData(form)].map(([name, value]) => [name, String(value)]));

    const found = validate(values);
    setErrors(found);
    setFailure(undefined);
    const firstInvalid = Object.keys(found).find((name) => found[name]);
    if (firstInvalid) {
      form.querySelector<HTMLElement>(`[name="${firstInvalid}"]`)?.focus();
      return;
    }

    setBusy(true);
    try {
      await submit(values);
    } catch (error) {
      setFailure(explain?.(error) ?? describeError(error));
    } finally {
      setBusy(false);
    }
  }

  const clearError = (name: string) =>
    setErrors((current) => (current[name] ? { ...current, [name]: undefined } : current));

  return { errors, failure, busy, clearError, onSubmit };
}
