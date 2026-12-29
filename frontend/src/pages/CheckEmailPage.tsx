import { useState } from "react";
import { useLocation } from "react-router";
import { api } from "../api";
import { Field } from "../components/Field";
import { FormFailure } from "../components/Notice";
import { useForm } from "../forms/useForm";
import { checkEmail } from "../forms/validation";

export function ResendForm({ email }: { email?: string | undefined }) {
  const [sent, setSent] = useState(false);
  const { errors, failure, busy, clearError, onSubmit } = useForm({
    validate: (values) => ({ email: checkEmail(values.email ?? "") }),
    submit: async (values) => {
      setSent(false);
      await api.resendVerification(values.email ?? "");
      setSent(true);
    },
  });

  return (
    <form method="post" noValidate onSubmit={onSubmit}>
      <Field label="Email" name="email" type="email" defaultValue={email} autoComplete="email" spellCheck={false} required error={errors.email} onEdit={clearError} />
      <FormFailure>{failure}</FormFailure>
      <p role="status" className="sent">{sent && "If this address belongs to an unverified account, a new email is on its way."}</p>
      <button type="submit" disabled={busy}>Send the email again</button>
    </form>
  );
}

export function CheckEmailPage() {
  const email = (useLocation().state as { email?: string } | null)?.email;
  return (
    <div className="sheet">
      <title>Check your email | Blog</title>
      <h1>Check your email</h1>
      <p className="lead">
        {email ? <>We sent a link to <b>{email}</b>.</> : "We sent a link to your email address."} Open it to finish creating your account.
      </p>
      <h2>No email?</h2>
      <p>Look in your spam folder first. You can ask for a new email once a minute.</p>
      <ResendForm email={email} />
    </div>
  );
}
