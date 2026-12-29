import { Link, useSearchParams } from "react-router";
import { api } from "../api";
import { ApiError } from "../api/types";
import { LoadError, Loading, Notice } from "../components/Notice";
import { PostList } from "../components/PostList";
import { useLoad } from "../useLoad";

export function SearchPage() {
  const query = useSearchParams()[0].get("q")?.trim() ?? "";
  const { data, error } = useLoad(`search:${query}`, async () => (query ? api.searchPosts(query) : []));
  const title = <title>{`Search: ${query} | Blog`}</title>;

  if (error instanceof ApiError && error.status === 503) {
    return (
      <Notice main title="Search is not working right now">
        {title}
        <p>The posts are still here. Try the search again in a few minutes, or <Link to="/">read the newest posts</Link>.</p>
      </Notice>
    );
  }
  if (error) return <LoadError error={error} />;
  if (!data) return <Loading />;
  if (!data.length) {
    return (
      <Notice main title={query ? `Nothing found for “${query}”` : "What are you looking for?"}>
        {title}
        <p>{query ? "Check the spelling, or try one word instead of a phrase." : "Type a word from a title or a post in the search field."}</p>
      </Notice>
    );
  }
  return (
    <>
      {title}
      <h1 className="medium">{data.length} {data.length === 1 ? "post" : "posts"} for “{query}”</h1>
      <PostList posts={data} />
    </>
  );
}
