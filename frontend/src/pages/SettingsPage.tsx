import { useState } from "react";
import { api } from "../api";
import type { User } from "../api/types";
import { Field } from "../components/Field";
import { FormFailure } from "../components/Notice";
import { RequireUser } from "../components/RequireUser";
import { useForm } from "../forms/useForm";
import { checkDelay, type DelayUnit, delayToSeconds, secondsToDelay } from "../forms/validation";
import { useSession } from "../session";

function SettingsForm({ user }: { user: User }) {
  const { setUser } = useSession();
  const [enabled, setEnabled] = useState(user.post_auto_reply);
  const [saved, setSaved] = useState(false);
  const initial = secondsToDelay(user.reply_after);
  const seconds = (values: Record<string, string>) => delayToSeconds(values.delay ?? "", values.unit as DelayUnit);

  const { errors, failure, busy, clearError, onSubmit } = useForm({
    validate: (values) => ({ delay: enabled ? checkDelay(seconds(values)) : undefined }),
    submit: async (values) => {
      setUser(await api.updateSettings({ post_auto_reply: enabled, reply_after: enabled ? seconds(values) : user.reply_after }));
      setSaved(true);
    },
  });

  function edit(name: string) {
    setSaved(false);
    clearError(name);
  }

  return (
    <form method="post" noValidate onSubmit={onSubmit}>
      <h2>Automatic replies</h2>
      <p>An AI writes the first comment under each of your new posts. Readers see that it is automatic.</p>
      <label className="check">
        <input type="checkbox" name="enabled" checked={enabled} onChange={(event) => {
          setEnabled(event.target.checked);
          edit("delay");
        }} />
        Reply to my new posts automatically
      </label>
      {enabled && (
        <div className="delay">
          <Field label="Wait for" name="delay" type="text" inputMode="decimal" autoComplete="off" defaultValue={initial.value} help="Up to 24 hours." error={errors.delay} onEdit={edit} />
          <div className="field">
            <label htmlFor="unit">Unit</label>
            <select id="unit" name="unit" defaultValue={initial.unit} onChange={() => edit("delay")}>
              <option value="minutes">minutes</option>
              <option value="hours">hours</option>
            </select>
          </div>
        </div>
      )}
      <FormFailure>{failure}</FormFailure>
      <p role="status" className="sent">{saved && "Your settings are saved."}</p>
      <button type="submit" disabled={busy}>Save changes</button>
    </form>
  );
}

export function SettingsPage() {
  return (
    <RequireUser>
      {(user) => (
        <div className="sheet">
          <title>Settings | Blog</title>
          <h1>Settings</h1>
          <dl className="account">
            <div><dt>Username</dt><dd>{user.username}</dd></div>
            <div><dt>Email</dt><dd>{user.email}</dd></div>
          </dl>
          <SettingsForm user={user} />
        </div>
      )}
    </RequireUser>
  );
}
