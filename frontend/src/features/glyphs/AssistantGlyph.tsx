/**
 * AssistantGlyph: an assistant's glyph, its picture drawn from its id. Each
 * id builds a small matrix whose eigenvalues, swept over two entries, are
 * drawn as contour lines; an assistant led by another inherits its lead's
 * matrix with a small mutation, so a lead and those it leads read as one
 * family. Always the same for the same id and lead.
 *
 * Decorative (the name is always beside it), so hidden from screen readers.
 * Used by the assistants list, AssistantCard and an assistant's page title.
 * The engine is the rest of features/glyphs/; looks: .assistant-glyph in
 * styles/studio.css.
 */

import { useMemo } from "react";
import type { Assistant } from "../../types/assistant";
import { assistantLineage } from "./assistantLineage";
import { drawGlyph } from "./drawGlyph";
import { SMALL_GLYPH_PIXELS } from "./glyphSettings";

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
  const lines = useMemo(
    () => drawGlyph(assistant.id, lineageKey ? lineageKey.split(">") : [], small, pixels),
    [assistant.id, lineageKey, small, pixels],
  );
  return (
    <svg
      className={["assistant-glyph", className].filter(Boolean).join(" ")}
      viewBox="0 0 100 100"
      width={pixels}
      height={pixels}
      aria-hidden="true"
    >
      {lines.map((line, index) => (
        <path key={index} d={line.path} stroke={line.tone ?? "var(--ink)"} strokeWidth={line.width} />
      ))}
    </svg>
  );
}
