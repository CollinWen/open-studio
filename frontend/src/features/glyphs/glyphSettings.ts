/**
 * Glyph settings: the fixed choices behind every assistant's glyph, in one
 * place, so the look is changed here and nowhere else.
 *
 * Changing any of these changes every glyph in the studio (they're drawn
 * fresh from each id, not stored). Used by the rest of features/glyphs/.
 */

/** The matrix is this many rows and columns: 5 gives a body with a few limbs. */
export const MATRIX_SIZE = 5;

/** How far an assistant drifts from its lead: each gene moves by up to this much of its range. */
export const MUTATION = 0.55;

/** The two swept entries each take this many values, so a glyph is drawn from 48 × 48 matrices. */
export const SWEEP_STEPS = 48;

/** Below this many pixels a glyph is drawn in its small cut: fewer, bolder lines. */
export const SMALL_GLYPH_PIXELS = 48;

/** A glyph is drawn once it's within this much of the screen (CSS margin), so it's ready as you scroll to it. */
export const GLYPH_NEAR_SCREEN_MARGIN = "400px";

/**
 * The family tones, earth pigments as oklch lightness, chroma and hue: ochre,
 * clay, terracotta, moss, sage, teal, slate, indigo, plum, rose. A family
 * takes one; the innermost contour is a shade darker.
 */
export const EARTH_TONES: [number, number, number][] = [
  [0.64, 0.11, 75],
  [0.58, 0.11, 45],
  [0.55, 0.13, 28],
  [0.58, 0.09, 130],
  [0.65, 0.06, 155],
  [0.58, 0.08, 195],
  [0.55, 0.07, 240],
  [0.5, 0.09, 275],
  [0.52, 0.1, 335],
  [0.62, 0.09, 8],
];
