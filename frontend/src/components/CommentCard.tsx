import type { Comment } from "../api/types";
import { formatDayAndTime } from "../dates";

export function CommentCard({ comment }: { comment: Comment }) {
  if (comment.is_blocked) {
    return (
      <li className="card returned">
        <p className="rts">Returned to sender</p>
        <p>This comment is hidden because it did not pass the content check.</p>
      </li>
    );
  }

  const time = <time dateTime={comment.date_posted}>{formatDayAndTime(comment.date_posted)}</time>;
  return (
    <li className={comment.is_auto_reply ? "card auto" : "card"}>
      <p className="says">{comment.content}</p>
      <div className="who">
        {comment.is_auto_reply ? (
          <p className="meter">
            <b>Automatic reply</b>
            <br />
            for {comment.owner_username}
          </p>
        ) : (
          <b>{comment.owner_username}</b>
        )}
        {time}
      </div>
    </li>
  );
}
