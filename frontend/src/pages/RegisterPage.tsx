import { Link, useNavigate } from "react-router";
import { api } from "../api";
import { ApiError } from "../api/types";
import { Field, PasswordField } from "../components/Field";
import { FormFailure } from "../components/Notice";
import { useForm } from "../forms/useForm";
import { checkEmail, checkNewPassword, checkUsername, PASSWORD_MIN, USERNAME_MAX, USERNAME_MIN } from "../forms/validation";

export function RegisterPage() {
  const navigate = useNavigate();
  const { errors, failure, busy, clearError, onSubmit } = useForm({
    validate: ({ username = "", email = "", password = "" }) => ({
      username: checkUsername(username),
      email: checkEmail(email),
      password: checkNewPassword(password),
    }),
    submit: async ({ username = "", email = "", password = "" }) => {
      await api.register({ username, email, password });
      navigate("/check-email", { state: { email } });
    },
    explain: (error) =>
      error instanceof ApiError && error.status === 400
        ? "This username or email address is already in use. Try another one, or log in."
        : undefined,
  });

  return (
    <div className="sheet">
      <title>Create an account | Blog</title>
      <h1>Create an account</h1>
      <form method="post" noValidate onSubmit={onSubmit}>
        <Field label="Username" name="username" help={`${USERNAME_MIN} to ${USERNAME_MAX} characters. Everyone can see it.`} autoComplete="username" autoCapitalize="none" autoCorrect="off" spellCheck={false} required error={errors.username} onEdit={clearError} />
        <Field label="Email" name="email" type="email" help="We send a link to this address. Other readers never see it." autoComplete="email" spellCheck={false} required error={errors.email} onEdit={clearError} />
        <PasswordField label="Password" name="password" help={`At least ${PASSWORD_MIN} characters.`} autoComplete="new-password" required error={errors.password} onEdit={clearError} />
        <FormFailure>{failure}</FormFailure>
        <button type="submit" disabled={busy}>Create account</button>
      </form>
      <p className="aside">Already have an account? <Link to="/login">Log in</Link></p>
    </div>
  );
}
