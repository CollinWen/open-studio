/**
 * AssistantGlyph: an assistant's glyph, its picture drawn from its id. Each
 * id builds a small matrix whose eigenvalues, swept over two entries, are
 * drawn as contour lines; an assistant led by another inherits its lead's
 * matrix with a small mutation, so a lead and those it leads read as one
 * family. Always the same for the same id and lead.
 *
 * A glyph already drawn shows at once. Otherwise its place is kept (the same
 * size, empty) and it's drawn once it comes near the screen, a glyph at a
 * time (glyphQueue), so a long list of assistants shows straight away and
 * its glyphs fill in after. One scrolled past before its turn is called off
 * until it comes back, so the glyphs on screen are always drawn first.
 *
 * Decorative (the name is always beside it), so hidden from screen readers.
 * Used by AssistantTag, AssistantPeek, AssistantCard and an assistant's page title.
 * The engine is the rest of features/glyphs/; looks: .assistant-glyph in
 * styles/studio.css.
 */

import { useEffect, useRef, useState } from "react";
import type { Assistant } from "../../types/assistant";
import { assistantLineage } from "./assistantLineage";
import { drawGlyph, drawnGlyph, type GlyphLine } from "./drawGlyph";
import { GLYPH_NEAR_SCREEN_MARGIN, SMALL_GLYPH_PIXELS } from "./glyphSettings";
import { queueGlyph } from "./glyphQueue";

interface Props {
  assistant: Assistant;
  /** Every assistant, to find its leads. */
  assistants: Assistant[];
  /** Its width and height in pixels: a whole number of graph squares. */
  pixels: number;
  className?: string;
}

export function AssistantGlyph({ assistant, assistants, pixels, className }: Props) {
  const lineageKey = assistantLineage(assistant, assistants).join(">");
  const small = pixels < SMALL_GLYPH_PIXELS;
  const lineage = lineageKey ? lineageKey.split(">") : [];
  const drawn = drawnGlyph(assistant.id, lineage, small, pixels);
  const [lines, setLines] = useState<GlyphLine[] | null>(drawn);
  const place = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (drawn) {
      setLines(drawn);
      return;
    }
    setLines(null);
    const element = place.current;
    if (!element) return;
    let callOff: (() => void) | undefined;
    const watcher = new IntersectionObserver(
      ([seen]) => {
        // Scrolled past before its turn: call it off, so the glyphs now on screen come first.
        callOff?.();
        callOff = undefined;
        if (!seen.isIntersecting) return;
        callOff = queueGlyph(() => {
          watcher.disconnect();
          setLines(drawGlyph(assistant.id, lineage, small, pixels));
        });
      },
      { rootMargin: GLYPH_NEAR_SCREEN_MARGIN },
    );
    watcher.observe(element);
    return () => {
      watcher.disconnect();
      callOff?.();
    };
    // `lineage` and `drawn` follow from these.
  }, [assistant.id, lineageKey, small, pixels]);

  return (
    <svg
      ref={place}
      className={["assistant-glyph", className].filter(Boolean).join(" ")}
      viewBox="0 0 100 100"
      width={pixels}
      height={pixels}
      aria-hidden="true"
    >
      {lines?.map((line, index) => (
        <path key={index} d={line.path} stroke={line.tone ?? "var(--ink)"} strokeWidth={line.width} />
      ))}
    </svg>
  );
}
