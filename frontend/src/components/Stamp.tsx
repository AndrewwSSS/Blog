import type { CSSProperties } from "react";
import type { Post } from "../api/types";
import { postmarkDate } from "../dates";
import { formatNumber } from "../forms/validation";
import { STAMP_ART } from "./stampArt";

/** The stamp (number of comments) with the postmark (date) over its edge. */
export function Stamp({ post }: { post: Pick<Post, "id" | "comments_count" | "date_posted"> }) {
  const art = STAMP_ART[post.id % STAMP_ART.length]!;
  const { day, month } = postmarkDate(post.date_posted);

  return (
    <div className="post-corner">
      <div className="stamp" style={{ "--bg": art.background, "--fg": art.color } as CSSProperties}>
        <div className="stamp-in">
          <svg className="art" viewBox="0 0 100 100" aria-hidden="true">{art.drawing}</svg>
          <span className="value">
            {formatNumber(post.comments_count)}
            <small> {post.comments_count === 1 ? "comment" : "comments"}</small>
          </span>
        </div>
      </div>
      <svg className="mark" viewBox="0 0 190 90" aria-hidden="true">
        <g fill="none" stroke="currentColor" strokeWidth="2.5">
          <circle cx="45" cy="45" r="40" />
          <circle cx="45" cy="45" r="27" />
          <path d="M90 25q12-9 24 0t24 0 24 0 24 0M92 39q12-9 24 0t24 0 24 0 24 0M92 53q12-9 24 0t24 0 24 0 24 0M90 67q12-9 24 0t24 0 24 0 24 0" />
        </g>
        <text x="45" y="45" textAnchor="middle">{day}</text>
        <text className="m" x="45" y="58" textAnchor="middle">{month}</text>
      </svg>
    </div>
  );
}
