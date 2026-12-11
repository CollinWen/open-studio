/**
 * SiteHeader: the running head, the top line of every page, drawn once by
 * App so it stays while pages change and load. Like the running head of a
 * printed grid, its few small words sit on the page's own columns: my name
 * on column 1, "about" on column 4 (where an entry's reading starts), the
 * studio on the far right; so the head and the page under it share edges.
 * It sticks to the top of the screen on solid paper (the graph paper
 * doesn't run under it), closed by a hairline. Scrolling down, it slides out of the
 * way; scrolling up, or moving the pointer up to where it sits, brings it
 * back (useHiddenWhileScrollingDown). It also comes back whenever a word
 * in it has the keyboard's focus. On the left, my name (which goes
 * home, the index) and "about"; on the far right, the way into the
 * studio: "owner" goes to the studio page, where the owner signs in; once
 * signed in it reads "studio", with a plus beside it.
 *
 * The plus (add an entry) adds `?add` to the current address, which opens
 * the entry form over whatever page you're on
 * (see features/studio/EntryFormModal.tsx).
 * The page you're on is highlighted the way every pick is: its word is in
 * the accent with a fine accent underline (about, studio).
 * Not here: counts and loading. A board's count sits beside its name in the
 * section line; a view on its way shows the studio mark where it will be.
 */

import { useRef } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { isOwnerSignedIn } from "../api/ownerSignIn";
import { Icon } from "./Icon";
import { useHiddenWhileScrollingDown } from "./useHiddenWhileScrollingDown";

const navWord = ({ isActive }: { isActive: boolean }) => (isActive ? "square is-current" : "square");

export function SiteHeader() {
  const isOwner = isOwnerSignedIn();
  const location = useLocation();
  const header = useRef<HTMLElement>(null);
  const hidden = useHiddenWhileScrollingDown(header);
  const withAdd = new URLSearchParams(location.search);
  withAdd.delete("edit");
  withAdd.set("add", "");

  return (
    <header ref={header} className={hidden ? "site-header is-hidden" : "site-header"}>
      <Link to="/" className="site-name">
        Collin Wen
      </Link>
      <nav className="site-nav site-nav-pages">
        <NavLink to="/about" className={navWord}>
          about
        </NavLink>
      </nav>
      <nav className="site-nav site-nav-studio" aria-label="studio">
        <NavLink to="/studio" className={navWord}>
          {isOwner ? "studio" : "owner"}
        </NavLink>
        {isOwner && (
          <Link to={{ search: withAdd.toString() }} replace className="icon-button" aria-label="add an entry">
            <Icon name="plus" />
          </Link>
        )}
      </nav>
    </header>
  );
}
