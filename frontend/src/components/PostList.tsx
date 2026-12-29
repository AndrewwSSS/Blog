import { Link } from "react-router";
import type { Post } from "../api/types";
import { formatDay } from "../dates";
import { Stamp } from "./Stamp";

const EXCERPT_LENGTH = 180;

export function excerpt(content: string): string {
  const text = content.split("\n", 1)[0]!.trim();
  if (text.length <= EXCERPT_LENGTH) return text;
  const cut = text.slice(0, EXCERPT_LENGTH);
  return `${cut.slice(0, Math.max(cut.lastIndexOf(" "), EXCERPT_LENGTH / 2)).trimEnd()}…`;
}

export function PostList({ posts, featureFirst = false }: { posts: Post[]; featureFirst?: boolean }) {
  return (
    <ul className={featureFirst ? "mail featured" : "mail"}>
      {posts.map((post) => (
        <li className="env" key={post.id}>
          <article>
            <p className="from">
              From {post.owner_username}
              <br />
              <time dateTime={post.date_posted}>{formatDay(post.date_posted)}</time>
            </p>
            <Stamp post={post} />
            <h2>
              <Link to={`/posts/${post.id}`}>{post.title}</Link>
            </h2>
            <p className="open">{excerpt(post.content)}</p>
          </article>
        </li>
      ))}
    </ul>
  );
}
