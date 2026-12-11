/**
 * Starts the frontend: loads the typeface (Inter) and the
 * global styles, then puts the App on the page. If the owner's password is
 * kept in this browser, it's checked first (api/ownerSignIn.ts), so a changed
 * one never shows owner controls; visitors skip the check.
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
import { App } from "./App";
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

forgetRefusedPassword().finally(() =>
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <App />
    </StrictMode>,
  ),
);
