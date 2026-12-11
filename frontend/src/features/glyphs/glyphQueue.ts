/**
 * glyphQueue: draws glyphs one at a time, each in a task of its own, so the
 * page gets a turn between them. A glyph takes tens of milliseconds to draw;
 * a list of hundreds of assistants drawn in one go held the whole page for
 * seconds. Each waiting drawing can be called off (when its glyph leaves the
 * page before its turn).
 *
 * Used by AssistantGlyph.
 */

const waiting: (() => void)[] = [];
let drawing = false;

/** Runs `draw` after those already waiting; returns a function that calls it off if it hasn't run. */
export function queueGlyph(draw: () => void): () => void {
  waiting.push(draw);
  if (!drawing) {
    drawing = true;
    setTimeout(drawNext, 0);
  }
  return () => {
    const at = waiting.indexOf(draw);
    if (at >= 0) waiting.splice(at, 1);
  };
}

function drawNext(): void {
  waiting.shift()?.();
  if (waiting.length) setTimeout(drawNext, 0);
  else drawing = false;
}
