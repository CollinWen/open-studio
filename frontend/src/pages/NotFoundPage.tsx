/**
 * NotFoundPage (any address no other route matches): says there's nothing
 * here, set large in a title field as every page opens, and links back to
 * the index along its foot, so a mistyped or old link never lands
 * on a blank page.
 *
 * Used by App.tsx as the last route, and by BoardPage for a board that
 * doesn't exist. A missing entry is handled by EntryPage.
 */

import { Link } from "react-router-dom";
import { SiteFooter } from "../components/SiteFooter";

export function NotFoundPage() {
  return (
    <>
      <main>
        <header className="title-field">
          <h1 className="display title-field-title">Nothing here</h1>
          <p className="title-field-foot">
            <Link to="/" className="is-underlined">
              Back to the index
            </Link>
          </p>
        </header>
      </main>
      <SiteFooter />
    </>
  );
}
