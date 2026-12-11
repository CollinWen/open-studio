/**
 * Earth tone: the colour of a glyph's inner contours. A family takes one of
 * EARTH_TONES by its top lead's id, each assistant down the line turns its
 * hue a few degrees, and the innermost line is a shade darker.
 *
 * Used by drawGlyph.ts.
 */

import type { GlyphGenome } from "./glyphGenome";
import { EARTH_TONES } from "./glyphSettings";

/** `depth` runs from 0 (the outer coloured line) to 1 (the innermost). */
export function earthTone(genome: GlyphGenome, depth: number): string {
  const [lightness, chroma, hue] = EARTH_TONES[Math.floor(genome.family * EARTH_TONES.length)];
  return `oklch(${round(lightness - depth * 0.1)} ${chroma} ${round(hue + genome.drift * 16)})`;
}

function round(value: number): number {
  return Math.round(value * 1000) / 1000;
}
