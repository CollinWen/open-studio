/**
 * drawGlyph: an assistant's glyph as lines to draw, from its id and its
 * leads' ids. The eigenvalue cloud becomes a density field; one heavily
 * softened outline (the membrane) wraps the whole form in one piece, and a few contour
 * lines inside it carry the family's earth tone. Small glyphs get fewer,
 * bolder lines.
 *
 * Pure and cached: the same id and line of leads always give the same
 * drawing, and drawnGlyph hands back one already drawn without drawing it.
 * Drawn by AssistantGlyph.tsx (a glyph at a time, glyphQueue.ts); the fixed
 * choices are in glyphSettings.ts.
 */

import { contourPath } from "./contourLines";
import { densityField, largestValue, soften, type Field } from "./densityField";
import { earthTone } from "./earthTone";
import { glyphCloud } from "./eigenvalueCloud";

export interface GlyphLine {
  path: string;
  /** A CSS colour; ink when null. */
  tone: string | null;
  /** Stroke width in the 100 × 100 box. */
  width: number;
}

const drawings = new Map<string, GlyphLine[]>();

/** The lines of `id`'s glyph, its leads from the top one down to its own; `small` for under SMALL_GLYPH_PIXELS. */
export function drawGlyph(id: string, lineage: string[], small: boolean, pixels: number): GlyphLine[] {
  const key = drawingKey(id, lineage, small, pixels);
  const cached = drawings.get(key);
  if (cached) return cached;

  const { genome, points } = glyphCloud(id, lineage);
  const cells = small ? 36 : 48;
  const field = densityField(points, cells, small ? 3 : 2);
  // Strokes at least about a pixel wide, whatever size the glyph is shown at.
  const thinnest = small ? 110 / pixels : 0;

  const lines: GlyphLine[] = [{ path: contourPath(...membrane(field, small)), tone: null, width: small ? Math.max(thinnest, 2.4) : 1 }];
  const levels = small ? 2 : 3;
  const highest = largestValue(field);
  const firstToned = Math.floor(levels / 2);
  for (let level = 0; level < levels; level++) {
    const height = highest * (0.16 + ((0.9 - 0.16) * level) / levels);
    const inner = level >= levels - 2;
    lines.push({
      path: contourPath(field, height),
      tone: level >= firstToned ? earthTone(genome, (level - firstToned) / Math.max(1, levels - 1 - firstToned)) : null,
      width: small ? Math.max(thinnest * 0.8, inner ? 2.2 : 1.5) : inner ? 0.85 : 0.4,
    });
  }
  drawings.set(key, lines);
  return lines;
}

/** The glyph's lines if it has been drawn already (they're kept), else null; never draws. */
export function drawnGlyph(id: string, lineage: string[], small: boolean, pixels: number): GlyphLine[] | null {
  return drawings.get(drawingKey(id, lineage, small, pixels)) ?? null;
}

function drawingKey(id: string, lineage: string[], small: boolean, pixels: number): string {
  return `${[...lineage, id].join(">")}|${small ? pixels : "full"}`;
}

/**
 * The membrane: the field softened until its parts run together into one
 * outline, helped by a faint ridge down the mirror axis. Parts far apart
 * need more softening, so it softens until the outline is one piece.
 */
function membrane(field: Field, small: boolean): [Field, number] {
  const cell = 100 / (field.length - 1);
  const top = largestValue(field);
  const rows = field.map((row) => row.some((value) => value > top * 0.14));
  const [first, last] = [rows.indexOf(true), rows.lastIndexOf(true)];
  let soft = soften(field, small ? 4 : 5);
  for (let extra = 0; ; extra++) {
    const highest = largestValue(soft);
    const ridged =
      first < 0
        ? soft
        : soft.map((row, j) =>
            j < first || j > last ? row : row.map((value, i) => value + highest * 0.16 * Math.exp(-((i * cell - 50) ** 2) / 18)),
          );
    if (countPieces(ridged, highest * 0.07) <= 1 || extra >= MOST_EXTRA_SOFTENING) return [ridged, highest * 0.07];
    soft = soften(soft, 2);
  }
}

/** Past this, a form is left in pieces rather than blurred into a blob. */
const MOST_EXTRA_SOFTENING = 8;

/** How many separate regions of the field rise above `height` (touching sideways or up and down). */
function countPieces(field: Field, height: number): number {
  const size = field.length;
  const seen = new Uint8Array(size * size);
  let pieces = 0;
  for (let start = 0; start < size * size; start++) {
    if (seen[start] || field[Math.floor(start / size)][start % size] <= height) continue;
    pieces++;
    const stack = [start];
    seen[start] = 1;
    while (stack.length) {
      const at = stack.pop()!;
      const [j, i] = [Math.floor(at / size), at % size];
      for (const [nj, ni] of [[j - 1, i], [j + 1, i], [j, i - 1], [j, i + 1]]) {
        const next = nj * size + ni;
        if (nj < 0 || ni < 0 || nj >= size || ni >= size || seen[next] || field[nj][ni] <= height) continue;
        seen[next] = 1;
        stack.push(next);
      }
    }
  }
  return pieces;
}
