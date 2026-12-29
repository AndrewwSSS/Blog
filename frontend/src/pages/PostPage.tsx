import { Link, useParams } from "react-router";
import { api } from "../api";
import { ApiError } from "../api/types";
import { Comments } from "../components/Comments";
import { LoadError, Loading } from "../components/Notice";
import { Stamp } from "../components/Stamp";
import { formatDay } from "../dates";
import { useSession } from "../session";
import { useLoad } from "../useLoad";
import { NotFoundPage } from "./NotFoundPage";

export function PostPage() {
  const id = Number(useParams().id);
  const { user } = useSession();
  const { data, error } = useLoad(`post:${id}:${user?.id ?? "guest"}`, async () => {
    const [post, comments] = await Promise.all([api.getPost(id), api.listComments(id, 1)]);
    return { post, comments };
  });

  if (error instanceof ApiError && error.status === 404) return <NotFoundPage />;
  if (error) return <LoadError error={error} />;
  if (!data) return <Loading />;

  const { post, comments } = data;
  const own = user?.id === post.owner_id;
  return (
    <>
      <title>{`${post.title} | Blog`}</title>
      {post.is_blocked && (
        <div className="returned own-hidden">
          <p className="rts">Returned to sender</p>
          <p>Only you can see this post, because it did not pass the content check. <Link to={`/posts/${post.id}/edit`}>Edit it</Link> and we will check it again.</p>
        </div>
      )}
      <article className="letter">
        <header>
          <p className="from">
            From {post.owner_username}
            <br />
            <time dateTime={post.date_posted}>{formatDay(post.date_posted)}</time>
            {own && !post.is_blocked && <><br /><Link to={`/posts/${post.id}/edit`}>Edit post</Link></>}
          </p>
          <Stamp post={post} />
          <h1>{post.title}</h1>
        </header>
        <div className="text">
          {post.content.split(/\n\s*\n/).map((paragraph, index) => <p key={index}>{paragraph}</p>)}
        </div>
      </article>
      {!post.is_blocked && <Comments key={post.id} post={post} firstPage={comments} />}
    </>
  );
}
