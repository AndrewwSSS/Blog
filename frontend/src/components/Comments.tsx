import { useState } from "react";
import { Link } from "react-router";
import { api } from "../api";
import type { Comment, Page, Post } from "../api/types";
import { describeError } from "../forms/errors";
import { useForm } from "../forms/useForm";
import { checkText, COMMENT_MAX, formatNumber } from "../forms/validation";
import { useSession } from "../session";
import { CommentCard } from "./CommentCard";
import { TextArea } from "./Field";
import { FormFailure } from "./Notice";

function CommentForm({ postId, onAdded }: { postId: number; onAdded: (comment: Comment) => void }) {
  const [formKey, setFormKey] = useState(0);
  const { errors, failure, busy, clearError, onSubmit } = useForm({
    validate: ({ content = "" }) => ({ content: checkText("The comment", content, COMMENT_MAX) }),
    submit: async ({ content = "" }) => {
      onAdded(await api.createComment(postId, content));
      setFormKey((key) => key + 1);
    },
  });

  return (
    <form className="composer" noValidate onSubmit={onSubmit}>
      <TextArea key={formKey} label="Write a postcard back" name="content" limit={COMMENT_MAX} rows={3} help="Your comment appears right away. We check it in the background and hide it if it is offensive." error={errors.content} onEdit={clearError} />
      <FormFailure>{failure}</FormFailure>
      <button type="submit" disabled={busy}>Send comment</button>
    </form>
  );
}

export function Comments({ post, firstPage }: { post: Post; firstPage: Page<Comment> }) {
  const { user } = useSession();
  const [loaded, setLoaded] = useState(firstPage);
  const [added, setAdded] = useState<Comment[]>([]);
  const [failure, setFailure] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function loadMore() {
    setBusy(true);
    setFailure(undefined);
    try {
      const next = await api.listComments(post.id, loaded.current_page + 1);
      setLoaded({ ...next, items: [...loaded.items, ...next.items] });
    } catch (error) {
      setFailure(describeError(error));
    } finally {
      setBusy(false);
    }
  }

  const loadedIds = new Set(loaded.items.map((comment) => comment.id));
  const ownNew = added.filter((comment) => !loadedIds.has(comment.id));
  const count = post.comments_count + added.length;

  return (
    <section className="replies" aria-labelledby="comments">
      <h2 id="comments">{count === 0 ? "No comments yet" : `${formatNumber(count)} ${count === 1 ? "comment" : "comments"}`}</h2>
      {loaded.items.length > 0 && <ul>{loaded.items.map((comment) => <CommentCard key={comment.id} comment={comment} />)}</ul>}
      {loaded.current_page < loaded.total_pages && (
        <button type="button" className="more" disabled={busy} onClick={loadMore}>Show more comments</button>
      )}
      <FormFailure>{failure}</FormFailure>
      <ul className="added" aria-live="polite">{ownNew.map((comment) => <CommentCard key={comment.id} comment={comment} />)}</ul>
      {user && <CommentForm postId={post.id} onAdded={(comment) => setAdded((list) => [...list, comment])} />}
      {user === null && (
        <p className="join">
          <Link to="/login" state={{ from: `/posts/${post.id}` }}>Log in</Link> or <Link to="/register">sign up</Link> to write {count === 0 ? "the first comment" : "a comment"}.
        </p>
      )}
    </section>
  );
}
