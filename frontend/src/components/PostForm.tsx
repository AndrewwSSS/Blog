import { Link } from "react-router";
import type { PostInput } from "../api/types";
import { useForm } from "../forms/useForm";
import { checkText, POST_MAX, TITLE_MAX } from "../forms/validation";
import { TextArea } from "./Field";
import { FormFailure } from "./Notice";

interface Props {
  heading: string;
  button: string;
  cancelTo: string;
  initial?: PostInput;
  save: (input: PostInput) => Promise<void>;
}

export function PostForm({ heading, button, cancelTo, initial, save }: Props) {
  const { errors, failure, busy, clearError, onSubmit } = useForm({
    validate: ({ title = "", content = "" }) => ({
      title: checkText("The title", title, TITLE_MAX),
      content: checkText("The post", content, POST_MAX),
    }),
    submit: ({ title = "", content = "" }) => save({ title: title.trim(), content }),
  });

  return (
    <form className="letter write" noValidate onSubmit={onSubmit}>
      <header>
        <h1>{heading}</h1>
        <p className="stamp-here" aria-hidden="true">Your stamp goes here</p>
      </header>
      <TextArea className="title-input" label="Title" name="title" limit={TITLE_MAX} rows={1} defaultValue={initial?.title} error={errors.title} onEdit={clearError} />
      <TextArea className="post-input" label="Post" name="content" limit={POST_MAX} rows={12} help="Leave an empty line to start a new paragraph." defaultValue={initial?.content} error={errors.content} onEdit={clearError} />
      <p className="promise">Your post appears right away. We check it in the background and hide it if it is offensive.</p>
      <FormFailure>{failure}</FormFailure>
      <div className="actions">
        <button type="submit" disabled={busy}>{button}</button>
        <Link to={cancelTo}>Cancel</Link>
      </div>
    </form>
  );
}
