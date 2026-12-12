/**
 * App: the route table (which URL shows which page; anything else gets the
 * not-found page), under the one site header, which stays put (and stays
 * up while a page loads), plus the owner's entry form, which opens over any page.
 * A newly opened page starts at the top (ScrollToTopOnNewPage).
 *
 * The studio and sketch pages are loaded only when opened (React.lazy), with
 * the studio mark while they arrive, so visitors never download the owner's
 * pages. For a signed-in owner they're fetched in the background as soon as
 * the site is up, so opening the studio doesn't wait on them.
 */

import { lazy, Suspense, useEffect } from "react";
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

const loadStudioPage = () => import("./pages/StudioPage");
const StudioPage = lazy(() => loadStudioPage().then((page) => ({ default: page.StudioPage })));
const SketchPage = lazy(() => import("./pages/SketchPage").then((page) => ({ default: page.SketchPage })));

export function App() {
  useEffect(() => {
    if (isOwnerSignedIn()) loadStudioPage().catch(() => undefined);
  }, []);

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
