import { BREAD_COMMENTS, BREAD_POST_ID, MORE_COMMENTS, SAMPLE_POSTS, type SampleComment } from "./sampleContent";
import { ApiError, type BlogApi, type Comment, type Page, type Post, type User } from "./types";

const POSTS_PER_PAGE = 6;
const COMMENTS_PER_PAGE = 5;
const HOUR_MS = 3_600_000;
const SESSION_KEY = "sample-username";

/**
 * Ways to see the less common screens while the site runs on sample data:
 * log in as "new_reader" (not verified) or "busy_reader" (too many attempts), register "tomas" (taken),
 * search for "offline" (search is down), open /verify/expired or /verify/used, or add ?sample=empty to /.
 */
export const SAMPLE = { unverified: "new_reader", limited: "busy_reader", searchDown: "offline" };

let posts: Post[] = SAMPLE_POSTS.map((post) => ({
  id: post.id,
  title: post.title,
  content: post.content,
  owner_id: ownerId(post.author),
  owner_username: post.author,
  comments_count: post.comments,
  date_posted: post.date,
  is_blocked: post.hidden ?? false,
}));
const comments = new Map<number, Comment[]>();
const settings = { post_auto_reply: true, reply_after: 1800 };
let nextId = 1000;

function ownerId(username: string): number {
  return [...username].reduce((sum, letter) => sum * 31 + letter.charCodeAt(0), 7) % 100_000;
}

function signedInUser(): User | null {
  const username = sessionStorage.getItem(SESSION_KEY);
  if (!username) return null;
  return { id: ownerId(username), username, email: `${username}@example.com`, ...settings };
}

function requireUser(): User {
  const user = signedInUser();
  if (!user) throw new ApiError(401, "Not authenticated");
  return user;
}

function toComment(comment: SampleComment, postId: number): Comment {
  const hidden = comment.kind === "hidden";
  return {
    id: nextId++,
    post_id: postId,
    content: hidden ? null : comment.content,
    owner_username: hidden ? null : comment.author,
    date_posted: comment.date,
    is_blocked: hidden,
    is_auto_reply: comment.kind === "auto",
  };
}

function commentsOf(post: Post): Comment[] {
  let list = comments.get(post.id);
  if (!list) {
    const first = post.id === BREAD_POST_ID ? BREAD_COMMENTS : [];
    list = first.map((comment) => toComment(comment, post.id));
    const start = new Date(first.at(-1)?.date ?? post.date_posted).getTime();
    const missing = post.comments_count - list.filter((comment) => !comment.is_blocked).length;
    for (let i = 0; i < missing; i++) {
      const sample = MORE_COMMENTS[i % MORE_COMMENTS.length]!;
      list.push(toComment({ ...sample, date: new Date(start + (i + 1) * HOUR_MS).toISOString() }, post.id));
    }
    comments.set(post.id, list);
  }
  return list;
}

function paginate<T>(items: T[], page: number, limit: number): Page<T> {
  return {
    items: items.slice((page - 1) * limit, page * limit),
    total_pages: Math.max(1, Math.ceil(items.length / limit)),
    current_page: page,
  };
}

function findPost(id: number): Post {
  const post = posts.find((candidate) => candidate.id === id);
  if (!post || (post.is_blocked && post.owner_id !== signedInUser()?.id)) {
    throw new ApiError(404, `Post with id ${id} not found`);
  }
  return post;
}

export const sampleApi: BlogApi = {
  async currentUser() {
    return signedInUser();
  },
  async login(username) {
    if (username === SAMPLE.limited) throw new ApiError(429, "Too many requests, try again later", 45);
    if (username === SAMPLE.unverified) throw new ApiError(401, "Inactive user, verify you account");
    if (!SAMPLE_POSTS.some((post) => post.author === username)) {
      throw new ApiError(401, "Incorrect username or password");
    }
    sessionStorage.setItem(SESSION_KEY, username);
    return requireUser();
  },
  async logout() {
    sessionStorage.removeItem(SESSION_KEY);
  },
  async register({ username }) {
    if (SAMPLE_POSTS.some((post) => post.author === username)) {
      throw new ApiError(400, "User with this username or email already exists.");
    }
  },
  async resendVerification() {},
  async verifyEmail(token) {
    if (token === "expired") throw new ApiError(401, "Invalid token");
    if (token === "used") throw new ApiError(400, "User is already active");
  },
  async updateSettings(input) {
    Object.assign(settings, input);
    return requireUser();
  },
  async listPosts(page) {
    const empty = new URLSearchParams(location.search).get("sample") === "empty";
    return paginate(empty ? [] : posts.filter((post) => !post.is_blocked), page, POSTS_PER_PAGE);
  },
  async searchPosts(query) {
    const text = query.toLowerCase();
    if (text === SAMPLE.searchDown) throw new ApiError(503, "Search is temporarily unavailable");
    return posts.filter((post) => !post.is_blocked && `${post.title} ${post.content}`.toLowerCase().includes(text));
  },
  async getPost(id) {
    return findPost(id);
  },
  async createPost(input) {
    const user = requireUser();
    const post: Post = {
      ...input,
      id: nextId++,
      owner_id: user.id,
      owner_username: user.username,
      comments_count: 0,
      date_posted: new Date().toISOString(),
      is_blocked: false,
    };
    posts = [post, ...posts];
    return post;
  },
  async updatePost(id, input) {
    const updated = { ...findPost(id), ...input };
    if (updated.owner_id !== requireUser().id) {
      throw new ApiError(403, `You do not have permission to update post with id ${id}`);
    }
    posts = posts.map((post) => (post.id === id ? updated : post));
    return updated;
  },
  async listComments(postId, page) {
    return paginate(commentsOf(findPost(postId)), page, COMMENTS_PER_PAGE);
  },
  async createComment(postId, content) {
    const user = requireUser();
    const post = findPost(postId);
    const comment = toComment({ author: user.username, content, date: new Date().toISOString() }, postId);
    commentsOf(post).push(comment);
    posts = posts.map((item) => (item.id === postId ? { ...item, comments_count: item.comments_count + 1 } : item));
    return comment;
  },
};
