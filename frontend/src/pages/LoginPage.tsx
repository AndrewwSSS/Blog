import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router";
import { api } from "../api";
import { ApiError } from "../api/types";
import { Field, PasswordField } from "../components/Field";
import { FormFailure } from "../components/Notice";
import { useForm } from "../forms/useForm";
import { useSession } from "../session";

/** Only a path inside this site, so a crafted link can't send the reader away after login. */
export function safeReturnPath(state: unknown): string {
  const from = (state as { from?: unknown } | null)?.from;
  return typeof from === "string" && /^\/(?![/\\])/.test(from) ? from : "/";
}

export function LoginPage() {
  const { setUser } = useSession();
  const navigate = useNavigate();
  const returnTo = safeReturnPath(useLocation().state);
  const [unverified, setUnverified] = useState(false);
  const { errors, failure, busy, clearError, onSubmit } = useForm({
    validate: ({ username, password }) => ({
      username: username ? undefined : "Enter your username.",
      password: password ? undefined : "Enter your password.",
    }),
    submit: async ({ username = "", password = "" }) => {
      setUnverified(false);
      setUser(await api.login(username, password));
      navigate(returnTo, { replace: true });
    },
    explain: (error) => {
      if (!(error instanceof ApiError) || error.status !== 401) return undefined;
      const inactive = error.message.startsWith("Inactive user");
      setUnverified(inactive);
      return inactive ? "Your email address is not verified yet. Open the link we sent you." : "The username or the password is wrong.";
    },
  });

  return (
    <div className="sheet">
      <title>Log in | Blog</title>
      <h1>Log in</h1>
      <form method="post" noValidate onSubmit={onSubmit}>
        <Field label="Username" name="username" autoComplete="username" autoCapitalize="none" autoCorrect="off" spellCheck={false} required error={errors.username} onEdit={clearError} />
        <PasswordField label="Password" name="password" autoComplete="current-password" required error={errors.password} onEdit={clearError} />
        <FormFailure>{failure}</FormFailure>
        {unverified && <p className="retry"><Link to="/check-email">Send the email again</Link></p>}
        <button type="submit" disabled={busy}>Log in</button>
      </form>
      <p className="aside">New here? <Link to="/register">Create an account</Link></p>
    </div>
  );
}
