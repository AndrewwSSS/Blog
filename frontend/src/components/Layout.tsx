import { type SubmitEvent, useEffect, useRef } from "react";
import { Link, Outlet, useLocation, useNavigate, useSearchParams } from "react-router";
import { api } from "../api";
import { useSession } from "../session";

function SearchForm() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const query = pathname === "/search" ? (params.get("q") ?? "") : "";

  function onSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = String(new FormData(event.currentTarget).get("q")).trim();
    if (text) navigate(`/search?${new URLSearchParams({ q: text })}`);
  }

  return (
    <search className="search">
      <form action="/search" onSubmit={onSubmit}>
        <label className="sr" htmlFor="q">Search posts</label>
        <input key={query} id="q" name="q" type="search" defaultValue={query} placeholder="Search posts" enterKeyHint="search" autoComplete="off" />
      </form>
    </search>
  );
}

export function Layout() {
  const { user, setUser } = useSession();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const main = useRef<HTMLElement>(null);
  const lastPath = useRef(pathname);

  // A new page starts at the top, and the keyboard continues from its content.
  useEffect(() => {
    if (lastPath.current === pathname) return;
    lastPath.current = pathname;
    window.scrollTo(0, 0);
    main.current?.focus({ preventScroll: true });
  }, [pathname]);

  async function logOut() {
    await api.logout();
    setUser(null);
    navigate("/");
  }

  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <header className="top">
        <Link className="brand" to="/">Blog</Link>
        <SearchForm />
        <nav aria-label="Main">
          {user && <Link to="/posts/new">Write</Link>}
          {user && <Link to="/settings">Settings</Link>}
          {user && <button type="button" className="plain" onClick={logOut}>Log out</button>}
          {user === null && <Link to="/register">Sign up</Link>}
          {user === null && <Link to="/login">Log in</Link>}
        </nav>
      </header>
      <main id="main" ref={main} tabIndex={-1}>
        <Outlet />
      </main>
    </>
  );
}
