/**
 * useCarouselTrack: keeps the carousel's row placed so the entry in focus
 * stands in the middle of the stage, and animates each change of focus:
 * every slide near the middle glides from where it stood to where it now
 * stands, growing or shrinking from its baseline (measured before and
 * after the change, then played back: the way a layout change is animated
 * without animating the layout itself). Placed again, without moving, when
 * a picture arrives and changes a slide's width.
 *
 * Call prepare() just before changing the focus. Used by EntryCarousel.
 * The motion's length and easing are the site's own (--motion-standard,
 * --ease-enter); with reduced motion the row simply moves.
 */

import { useLayoutEffect, useRef, type RefObject } from "react";

// Slides this far either side of the one in focus are animated; the rest are off the screen.
const ANIMATED_AROUND = 10;

export function useCarouselTrack(stage: RefObject<HTMLElement | null>, track: RefObject<HTMLElement | null>, index: number) {
  const before = useRef<Map<Element, DOMRect> | null>(null);
  const latestIndex = useRef(index);
  latestIndex.current = index;

  const place = () => {
    const slide = track.current?.children[latestIndex.current] as HTMLElement | undefined;
    if (!stage.current || !track.current || !slide) return;
    const shift = stage.current.clientWidth / 2 - (slide.offsetLeft + slide.offsetWidth / 2);
    track.current.style.transform = `translateX(${shift}px)`;
  };

  const prepare = () => {
    const slides = [...(track.current?.children ?? [])];
    before.current = new Map(
      slides
        .filter((_, place) => Math.abs(place - latestIndex.current) <= ANIMATED_AROUND)
        .map((slide) => [slide, slide.getBoundingClientRect()]),
    );
  };

  // Before the browser paints, so nothing is ever seen in the wrong place.
  useLayoutEffect(() => {
    place();
    const first = before.current;
    before.current = null;
    if (!first || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const { duration, easing } = siteMotion();
    for (const [slide, was] of first) {
      const now = slide.getBoundingClientRect();
      if (!slide.isConnected || !now.width || !now.height) continue;
      const dx = was.left + was.width / 2 - (now.left + now.width / 2);
      const dy = was.bottom - now.bottom;
      const from = `translate(${dx}px, ${dy}px) scale(${was.width / now.width}, ${was.height / now.height})`;
      slide.animate([{ transform: from }, { transform: "none" }], { duration, easing });
    }
  }, [index]);

  // A picture arriving changes its slide's width, and so where the middle is.
  useLayoutEffect(() => {
    if (!track.current) return;
    const watcher = new ResizeObserver(place);
    watcher.observe(track.current);
    if (stage.current) watcher.observe(stage.current);
    return () => watcher.disconnect();
  }, []);

  return { prepare };
}

/** The site's standard motion, read from its tokens (styles/tokens.css). */
function siteMotion() {
  const styles = getComputedStyle(document.documentElement);
  const length = styles.getPropertyValue("--motion-standard").trim();
  const duration = length.endsWith("ms") ? parseFloat(length) : parseFloat(length) * 1000;
  return { duration: duration || 300, easing: styles.getPropertyValue("--ease-enter").trim() || "ease-out" };
}
