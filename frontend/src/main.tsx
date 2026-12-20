/**
 * Starts the frontend: loads the typeface (Inter) and the
 * global styles, then puts the App on the page. If the owner's password is
 * kept in this browser, it's checked first (api/ownerSignIn.ts), so a changed
 * one never shows owner controls; visitors skip the check. Opening a studio
 * address, it also waits briefly (STUDIO_CODE_WAIT_MS) for the studio's code,
 * which loads at the same time (App.tsx, studioCodeLoaded), so the studio
 * usually shows in one go; if the code takes longer, the header and the
 * studio mark show while it arrives, never a blank page.
 *
 * The studio and the entry form are loaded only when opened (App.tsx). A tab
 * left open across a deploy asks for files the new release no longer has;
 * instead of a blank page, the site reloads once at the same address and
 * picks up the new release. Not again within a minute, so a file that's
 * really broken can't reload it forever.
 */

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/inter";
import { forgetRefusedPassword } from "./api/ownerSignIn";
import { App, studioCodeLoaded } from "./App";
import "./styles/global.css";

// When the last reload after a missing file happened (kept for this tab only).
const RELOADED_AT = "open-studio-reloaded-for-new-release";
const RELOAD_AGAIN_AFTER_MS = 60_000;

window.addEventListener("vite:preloadError", () => {
  const last = Number(sessionStorage.getItem(RELOADED_AT) ?? 0);
  if (Date.now() - last < RELOAD_AGAIN_AFTER_MS) return;
  sessionStorage.setItem(RELOADED_AT, String(Date.now()));
  window.location.reload();
});

// How long a studio address may stay blank waiting for its code before the studio mark shows instead.
const STUDIO_CODE_WAIT_MS = 400;
const opensStudio = window.location.pathname.startsWith("/studio");
const studioCodeOrTimeUp = Promise.race([studioCodeLoaded, new Promise((done) => setTimeout(done, STUDIO_CODE_WAIT_MS))]);

Promise.all([forgetRefusedPassword().catch(() => undefined), opensStudio ? studioCodeOrTimeUp : undefined]).finally(() =>
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <App />
    </StrictMode>,
  ),
);
