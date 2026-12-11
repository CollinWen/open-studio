/**
 * SiteFooter: the colophon, the last line of the page under a hairline, in
 * the running head's small size and on its columns: the studio mark and
 * the year on column 1, the version and a link to the about page on
 * column 4, the light/dark pick (ThemeChoice) at the far end. (The way into the studio is in the header.)
 * Pointing at the mark plays its sweep. The version the site was deployed
 * as (v0.1.4) sits after the year, so you can see what's live; deploy.py sets it.
 */

import { Link } from "react-router-dom";
import { LabelRow } from "./LabelRow";
import { StudioMark } from "./StudioMark";
import { ThemeChoice } from "./ThemeChoice";

const SITE_VERSION = import.meta.env.VITE_STUDIO_VERSION || "dev";

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <LabelRow rule="single">
        <div className="site-footer-line">
          <span className="site-footer-sign quiet">
            <StudioMark />© {new Date().getFullYear()}
          </span>
          <p className="word-list quiet site-footer-pages">
            <span>{SITE_VERSION}</span>
            <Link to="/about">about</Link>
          </p>
          <div className="site-footer-theme">
            <ThemeChoice />
          </div>
        </div>
      </LabelRow>
    </footer>
  );
}
