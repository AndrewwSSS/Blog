import { Link } from "react-router";
import { Notice } from "../components/Notice";

export function NotFoundPage() {
  return (
    <Notice main mark="Address unknown" title="There is nothing at this address">
      <title>Page not found | Blog</title>
      <p>The post may have been deleted or hidden, or the link has a mistake in it.</p>
      <p><Link to="/">Go to the newest posts</Link></p>
    </Notice>
  );
}
