/**
 * Seeded random numbers for glyphs: a short text (an assistant's id plus a
 * purpose, "gen:d2f058cd") always gives the same stream of numbers between
 * 0 and 1, so the same id always draws the same glyph.
 *
 * FNV-1a with a final mix for the seed, mulberry32 for the stream. Used by
 * glyphGenome.ts and eigenvalueCloud.ts.
 */

export type RandomStream = () => number;

/** A stream of numbers in [0, 1) for one purpose and one id. */
export function seededStream(purpose: string, id: string): RandomStream {
  return streamFromSeed(hashText(`${purpose}:${id.trim().toLowerCase()}`));
}

function hashText(text: string): number {
  let hash = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) {
    hash ^= text.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193);
  }
  hash ^= hash >>> 16;
  hash = Math.imul(hash, 0x85ebca6b);
  hash ^= hash >>> 13;
  hash = Math.imul(hash, 0xc2b2ae35);
  hash ^= hash >>> 16;
  return hash >>> 0;
}

function streamFromSeed(seed: number): RandomStream {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
