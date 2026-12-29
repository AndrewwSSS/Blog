import { type InputHTMLAttributes, type ReactNode, type TextareaHTMLAttributes, useId, useState } from "react";
import { countCharacters, formatNumber } from "../forms/validation";

interface BaseProps {
  label: string;
  name: string;
  error?: string | undefined;
  help?: ReactNode;
  onEdit: (name: string) => void;
}

function Messages({ id, error, help }: { id: string; error: string | undefined; help: ReactNode }) {
  return (
    <>
      {help && <p className="help" id={`${id}-help`}>{help}</p>}
      <p className="error" id={`${id}-error`} aria-live="polite">{error}</p>
    </>
  );
}

const describedBy = (id: string, error: string | undefined, help: ReactNode) =>
  [error && `${id}-error`, help && `${id}-help`].filter(Boolean).join(" ") || undefined;

export function Field({ label, name, error, help, onEdit, ...input }: BaseProps & InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input {...input} id={id} name={name} aria-invalid={!!error} aria-describedby={describedBy(id, error, help)} onInput={() => onEdit(name)} />
      <Messages id={id} error={error} help={help} />
    </div>
  );
}

export function PasswordField(props: BaseProps & InputHTMLAttributes<HTMLInputElement>) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="password">
      <Field {...props} type={visible ? "text" : "password"} autoCapitalize="none" spellCheck={false} />
      <button type="button" className="plain" aria-pressed={visible} onClick={() => setVisible(!visible)}>
        {visible ? "Hide password" : "Show password"}
      </button>
    </div>
  );
}

interface TextAreaProps extends BaseProps, Omit<TextareaHTMLAttributes<HTMLTextAreaElement>, "name"> {
  limit: number;
}

export function TextArea({ label, name, error, help, limit, onEdit, defaultValue = "", ...textarea }: TextAreaProps) {
  const id = useId();
  const [count, setCount] = useState(countCharacters(String(defaultValue)));
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <textarea
        {...textarea}
        id={id}
        name={name}
        defaultValue={defaultValue}
        aria-invalid={!!error}
        aria-describedby={describedBy(id, error, true)}
        onInput={(event) => {
          setCount(countCharacters(event.currentTarget.value));
          onEdit(name);
        }}
      />
      <Messages
        id={id}
        error={error}
        help={<>{help && <span>{help} </span>}<span className={count > limit ? "over" : undefined}>{formatNumber(count)} of {formatNumber(limit)} characters</span></>}
      />
    </div>
  );
}
