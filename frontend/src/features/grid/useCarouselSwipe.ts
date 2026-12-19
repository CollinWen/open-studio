/**
 * useCarouselSwipe: the gestures that move the carousel one entry at a
 * time: a swipe (finger, pen or a dragged mouse) and a sideways trackpad
 * stroke. Returns the handlers to spread on the stage, and wasDragged,
 * which tells a click at the end of a swipe from a real click (so a swipe
 * never opens an entry). Up-and-down movement is left to the page.
 *
 * Used by EntryCarousel.
 */

import { useRef, type PointerEvent, type WheelEvent } from "react";

// How far a swipe or a stroke must go (in pixels) before it counts as one step.
const SWIPE_DISTANCE = 40;
const STROKE_DISTANCE = 60;
// After a step, a trackpad keeps sending the stroke's tail; it's ignored for this long.
const STROKE_REST_MS = 350;

export function useCarouselSwipe(step: (direction: 1 | -1) => void) {
  const start = useRef<{ x: number; y: number } | null>(null);
  const dragged = useRef(false);
  const stroke = useRef({ distance: 0, restUntil: 0 });

  const onPointerDown = (event: PointerEvent) => {
    start.current = { x: event.clientX, y: event.clientY };
    dragged.current = false;
  };
  const onPointerUp = (event: PointerEvent) => {
    if (!start.current) return;
    const dx = event.clientX - start.current.x;
    const dy = event.clientY - start.current.y;
    start.current = null;
    if (Math.abs(dx) < SWIPE_DISTANCE || Math.abs(dx) < Math.abs(dy)) return;
    dragged.current = true;
    step(dx < 0 ? 1 : -1);
  };
  const onWheel = (event: WheelEvent) => {
    if (Math.abs(event.deltaX) <= Math.abs(event.deltaY)) return;
    const now = Date.now();
    if (now < stroke.current.restUntil) return;
    stroke.current.distance += event.deltaX;
    if (Math.abs(stroke.current.distance) < STROKE_DISTANCE) return;
    step(stroke.current.distance > 0 ? 1 : -1);
    stroke.current = { distance: 0, restUntil: now + STROKE_REST_MS };
  };

  return {
    handlers: { onPointerDown, onPointerUp, onPointerCancel: () => (start.current = null), onWheel },
    wasDragged: () => dragged.current,
  };
}
