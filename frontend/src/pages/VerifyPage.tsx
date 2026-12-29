import { Link, useParams } from "react-router";
import { api } from "../api";
import { ApiError } from "../api/types";
import { LoadError, Loading, Notice } from "../components/Notice";
import { useLoad } from "../useLoad";
import { ResendForm } from "./CheckEmailPage";

export function VerifyPage() {
  const token = useParams().token ?? "";
  const { data, error } = useLoad(`verify:${token}`, async () => {
    await api.verifyEmail(token);
    return true;
  });
  const title = <title>Verify your email | Blog</title>;
  const status = error instanceof ApiError ? error.status : undefined;

  if (data || status === 400) {
    return (
      <Notice main title={data ? "Your account is ready" : "This address is already verified"}>
        {title}
        <p>{data ? "Your email address is verified. Now you can write posts and comments." : "There is nothing left to do here."}</p>
        <p><Link className="button" to="/login">Log in</Link></p>
      </Notice>
    );
  }
  if (status === 401 || status === 404) {
    return (
      <div className="sheet">
        {title}
        <p className="rts">Returned to sender</p>
        <h1>This link no longer works</h1>
        <p className="lead">It is too old, or a part of it is missing. Send yourself a new one.</p>
        <ResendForm />
      </div>
    );
  }
  return error ? <LoadError error={error} /> : <Loading />;
}
