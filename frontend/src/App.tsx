/**
 * App: the route table (which URL shows which page; anything else gets the
 * not-found page), under the one site header, which stays put (and stays
 * up while a page loads), plus the owner's entry form, which opens over any page.
 * A newly opened page starts at the top (ScrollToTopOnNewPage).
 *
 * The studio and sketch pages are loaded only when opened (React.lazy), with
 * the studio mark while they arrive, so visitors never download the owner's
 * pages. For a signed-in owner the studio's are fetched from the moment this
 * file runs, alongside the sign-in check (main.tsx), not after it
 * (studioCodeLoaded), so opening the studio doesn't wait on them in turn.
 */

import { lazy, Suspense } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { isOwnerSignedIn } from "./api/ownerSignIn";
import { LoadingMark } from "./components/LoadingMark";
import { ScrollToTopOnNewPage } from "./components/ScrollToTopOnNewPage";
import { SiteHeader } from "./components/SiteHeader";
import { EntryFormModal } from "./features/studio/EntryFormModal";
import { AboutPage } from "./pages/AboutPage";
import { EntryPage } from "./pages/EntryPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { BoardPage } from "./pages/BoardPage";

type StudioModule = typeof import("./pages/StudioPage");
// The studio's code once it has arrived, so the route can show it without suspending.
let loadedStudio: StudioModule | null = null;
const loadStudioPage = () =>
  import("./pages/StudioPage").then((page) => {
    loadedStudio = page;
    return page;
  });
// Code already in is handed over at once (a thenable that answers straight away), so React doesn't
// suspend and hold the studio mark on screen for its minimum time; otherwise it's loaded as usual.
const StudioPage = lazy(() => {
  const loaded = loadedStudio;
  if (!loaded) return loadStudioPage().then((page) => ({ default: page.StudioPage }));
  const answeredAtOnce = { then: (settle: (page: { default: StudioModule["StudioPage"] }) => void) => settle({ default: loaded.StudioPage }) };
  return answeredAtOnce as unknown as Promise<{ default: StudioModule["StudioPage"] }>;
});
const SketchPage = lazy(() => import("./pages/SketchPage").then((page) => ({ default: page.SketchPage })));

/**
 * For a signed-in owner, the studio's code, loading from the moment this file runs (while main.tsx
 * checks the password); settled at once for a visitor. main.tsx waits briefly for it before
 * showing a studio address, so the studio usually shows in one go; if it takes longer, the studio
 * mark shows while it arrives.
 */
export const studioCodeLoaded: Promise<unknown> = isOwnerSignedIn()
  ? loadStudioPage().catch(() => undefined)
  : Promise.resolve();

export function App() {
  return (
    <BrowserRouter>
      <ScrollToTopOnNewPage />
      <SiteHeader />
      <Suspense fallback={<LoadingMark />}>
        <Routes>
          <Route path="/" element={<BoardPage />} />
          <Route path="/b/:board" element={<BoardPage />} />
          <Route path="/entry/:id" element={<EntryPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/studio" element={<StudioPage />} />
          <Route path="/studio/:section" element={<StudioPage />} />
          <Route path="/studio/:section/:item" element={<StudioPage />} />
          <Route path="/sketch" element={<SketchPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </Suspense>
      <EntryFormModal />
    </BrowserRouter>
  );
}
