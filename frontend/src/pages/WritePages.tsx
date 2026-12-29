import { useNavigate, useParams } from "react-router";
import { api } from "../api";
import { ApiError, type User } from "../api/types";
import { LoadError, Loading } from "../components/Notice";
import { PostForm } from "../components/PostForm";
import { RequireUser } from "../components/RequireUser";
import { useLoad } from "../useLoad";
import { NotFoundPage } from "./NotFoundPage";

export function NewPostPage() {
  const navigate = useNavigate();
  return (
    <RequireUser>
      {() => (
        <>
          <title>Write a post | Blog</title>
          <PostForm heading="Write a post" button="Publish post" cancelTo="/" save={async (input) => {
            const post = await api.createPost(input);
            navigate(`/posts/${post.id}`);
          }} />
        </>
      )}
    </RequireUser>
  );
}

function EditPost({ id, user }: { id: number; user: User }) {
  const navigate = useNavigate();
  const { data: post, error } = useLoad(`edit:${id}`, () => api.getPost(id));

  if (error instanceof ApiError && error.status === 404) return <NotFoundPage />;
  if (error) return <LoadError error={error} />;
  if (!post) return <Loading />;
  if (post.owner_id !== user.id) return <LoadError error={new ApiError(403, "Not the author")} />;
  return (
    <>
      <title>Edit post | Blog</title>
      <PostForm heading="Edit your post" button="Save changes" cancelTo={`/posts/${id}`} initial={post} save={async (input) => {
        await api.updatePost(id, input);
        navigate(`/posts/${id}`);
      }} />
    </>
  );
}

export function EditPostPage() {
  const id = Number(useParams().id);
  return <RequireUser>{(user) => <EditPost key={id} id={id} user={user} />}</RequireUser>;
}
