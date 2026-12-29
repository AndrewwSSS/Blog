import { Link, useSearchParams } from "react-router";
import { api } from "../api";
import { LoadError, Loading, Notice } from "../components/Notice";
import { PostList } from "../components/PostList";
import { useLoad } from "../useLoad";

export function HomePage() {
  const [params] = useSearchParams();
  const page = Math.max(1, Math.trunc(Number(params.get("page"))) || 1);
  const { data, error } = useLoad(`posts:${page}`, () => api.listPosts(page));

  if (error) return <LoadError error={error} />;
  if (!data) return <Loading />;
  return (
    <>
      <title>Blog</title>
      <h1 className="big">{data.items.length ? "You’ve got post" : "No post today"}</h1>
      {data.items.length ? (
        <PostList posts={data.items} featureFirst />
      ) : page > 1 ? (
        <Notice title="There are no posts this far back"><p><Link to="/">Go to the newest posts</Link></p></Notice>
      ) : (
        <Notice title="Nobody has written anything yet"><p><Link to="/posts/new">Write the first post</Link></p></Notice>
      )}
      {data.items.length > 0 && (
        <nav className="pager" aria-label="Pages">
          <span>{page > 1 && <Link to={page === 2 ? "/" : `/?page=${page - 1}`}>Newer posts</Link>}</span>
          <span>Page {page} of {data.total_pages}</span>
          <span>{page < data.total_pages && <Link to={`/?page=${page + 1}`}>Older posts</Link>}</span>
        </nav>
      )}
    </>
  );
}
