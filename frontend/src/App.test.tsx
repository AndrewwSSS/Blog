import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { api } from "./api";
import { App } from "./App";
import { safeReturnPath } from "./pages/LoginPage";

const BREAD = "/posts/9";

beforeEach(() => {
  sessionStorage.clear();
  vi.stubGlobal("scrollTo", vi.fn());
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const open = (path: string) => render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);
const type = (label: string, value: string) => fireEvent.input(screen.getByLabelText(label), { target: { value } });
const press = (name: string) => fireEvent.click(within(screen.getByRole("main")).getByRole("button", { name }));
const logIn = () => api.login("tomas", "any password");

it("shows the newest post first and leaves hidden posts out", async () => {
  open("/");
  const titles = await screen.findAllByRole("heading", { level: 2 });
  expect(titles[0]?.textContent).toContain("grandmother’s radio");
  expect(screen.queryByText(/shouted at my printer/)).toBeNull();
});

it("shows a hidden comment without text and marks an automatic reply", async () => {
  open(BREAD);
  const hidden = (await screen.findByText("Returned to sender")).closest("li")!;
  expect(hidden.textContent).toBe("Returned to senderThis comment is hidden because it did not pass the content check.");
  expect(screen.getByText("Automatic reply").parentElement?.textContent).toContain("for tomas");
});

it("loads more comments below the first ones", async () => {
  open(BREAD);
  await screen.findByText("Nine hours!");
  const before = screen.getAllByRole("listitem").length;
  press("Show more comments");
  await waitFor(() => expect(screen.getAllByRole("listitem")).toHaveLength(before + 5));
});

it("asks a visitor to log in instead of showing the comment form", async () => {
  open(BREAD);
  await screen.findByText("Nine hours!");
  expect(screen.queryByLabelText("Write a postcard back")).toBeNull();
  expect(screen.getByRole("link", { name: "sign up" })).toBeTruthy();
});

it("shows markup in a comment as plain text", async () => {
  await logIn();
  const { container } = open(BREAD);
  await screen.findByLabelText("Write a postcard back");
  type("Write a postcard back", "<img src=x onerror=alert(1)>");
  press("Send comment");
  expect(await screen.findByText("<img src=x onerror=alert(1)>")).toBeTruthy();
  expect(container.querySelector("img")).toBeNull();
});

it("sends a comment only once on a double click", async () => {
  await logIn();
  const create = vi.spyOn(api, "createComment");
  open(BREAD);
  await screen.findByLabelText("Write a postcard back");
  type("Write a postcard back", "Only once, please");
  press("Send comment");
  press("Send comment");
  await screen.findByText("Only once, please");
  expect(create).toHaveBeenCalledTimes(1);
});

it("keeps the text of a post when saving fails", async () => {
  await logIn();
  vi.spyOn(api, "createPost").mockRejectedValue(new TypeError("Failed to fetch"));
  open("/posts/new");
  await screen.findByLabelText("Title");
  type("Title", "A title");
  type("Post", "Long text");
  press("Publish post");
  expect((await screen.findByRole("alert")).textContent).toContain("Check your connection");
  expect((screen.getByLabelText("Post") as HTMLTextAreaElement).value).toBe("Long text");
});

it("moves focus to the first field with an error", async () => {
  open("/register");
  press("Create account");
  const username = await screen.findByLabelText("Username");
  expect(document.activeElement).toBe(username);
  expect(username.getAttribute("aria-invalid")).toBe("true");
});

it.each([
  ["busy_reader", "Too many attempts. Try again in 45 seconds."],
  ["new_reader", "Your email address is not verified yet."],
  ["nobody", "The username or the password is wrong."],
])("explains a failed login for %s", async (username, message) => {
  open("/login");
  type("Username", username);
  type("Password", "any password");
  press("Log in");
  expect((await screen.findByText(new RegExp(message))).closest("[role=alert]")).toBeTruthy();
});

it("returns to the page that asked for a login", async () => {
  open("/settings");
  await screen.findByRole("heading", { name: "Log in" });
  type("Username", "tomas");
  type("Password", "any password");
  press("Log in");
  expect(await screen.findByRole("heading", { name: "Settings" })).toBeTruthy();
});

it.each(["https://evil.example", "//evil.example", "/\\evil.example", undefined, 5])("never returns to %s after login", (from) => {
  expect(safeReturnPath({ from })).toBe("/");
});

it("shows a hidden post only to its author", async () => {
  open("/posts/13");
  expect(await screen.findByText("There is nothing at this address")).toBeTruthy();
  cleanup();
  await logIn();
  open("/posts/13");
  expect(await screen.findByText(/Only you can see this post/)).toBeTruthy();
});

it("does not let a reader edit someone else’s post", async () => {
  await logIn();
  open("/posts/12/edit");
  expect(await screen.findByText("Only the author can change this post.")).toBeTruthy();
});

it.each([
  ["/search?q=bread", "1 post for “bread”"],
  ["/search?q=zebra", "Nothing found for “zebra”"],
  ["/search?q=offline", "Search is not working right now"],
  ["/verify/abc", "Your account is ready"],
  ["/verify/used", "This address is already verified"],
  ["/verify/expired", "This link no longer works"],
  ["/posts/abc", "There is nothing at this address"],
  ["/nowhere", "There is nothing at this address"],
])("%s says “%s”", async (path, heading) => {
  open(path);
  expect(await screen.findByRole("heading", { level: 1, name: heading })).toBeTruthy();
});
