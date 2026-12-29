export interface Post {
  id: number;
  title: string;
  content: string;
  owner_id: number;
  owner_username: string;
  comments_count: number;
  date_posted: string;
  is_blocked: boolean;
}

/** A blocked comment arrives as a placeholder: no text and no author. */
export interface Comment {
  id: number;
  post_id: number;
  content: string | null;
  owner_username: string | null;
  date_posted: string;
  is_blocked: boolean;
  is_auto_reply: boolean;
}

export interface Page<T> {
  items: T[];
  total_pages: number;
  current_page: number;
}

export interface User {
  id: number;
  username: string;
  email: string;
  post_auto_reply: boolean;
  /** Seconds. */
  reply_after: number;
}

export interface PostInput {
  title: string;
  content: string;
}

export interface RegisterInput {
  username: string;
  email: string;
  password: string;
}

export type SettingsInput = Pick<User, "post_auto_reply" | "reply_after">;

export class ApiError extends Error {
  readonly status: number;
  /** Seconds until the next try, from the Retry-After header. */
  readonly retryAfter: number | undefined;

  constructor(status: number, detail: string, retryAfter?: number) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

export interface BlogApi {
  currentUser(): Promise<User | null>;
  login(username: string, password: string): Promise<User>;
  logout(): Promise<void>;
  register(input: RegisterInput): Promise<void>;
  resendVerification(email: string): Promise<void>;
  verifyEmail(token: string): Promise<void>;
  updateSettings(input: SettingsInput): Promise<User>;
  listPosts(page: number): Promise<Page<Post>>;
  searchPosts(query: string): Promise<Post[]>;
  getPost(id: number): Promise<Post>;
  createPost(input: PostInput): Promise<Post>;
  updatePost(id: number, input: PostInput): Promise<Post>;
  listComments(postId: number, page: number): Promise<Page<Comment>>;
  createComment(postId: number, content: string): Promise<Comment>;
}
