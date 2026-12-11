/**
 * Glyph genome: the numbers a glyph is drawn from, inherited down a line of
 * assistants. The top lead's id sets them; each assistant below it nudges
 * every number by up to MUTATION, using its own id, so a cohort shares a
 * body and each member is its own variation.
 *
 * Used by eigenvalueCloud.ts (the matrix) and drawGlyph.ts (the tone).
 */

import { MUTATION } from "./glyphSettings";
import { seededStream } from "./seededRandom";

/** 25 matrix offsets, then spare genes; gene 30 is how far the sweep reaches. */
const GENE_COUNT = 32;
export const SWEEP_REACH_GENE = 30;

export interface GlyphGenome {
  /** Every gene, a number between 0 and 1. */
  genes: number[];
  /** The top lead's id: it fixes the matrix's skeleton and the family's tone. */
  rootId: string;
  /** Which family tone, between 0 and 1. */
  family: number;
  /** How far the tone has drifted down the line, roughly −1 to 1. */
  drift: number;
}

/** The genome of `id`, whose leads run from the top one (`lineage[0]`) to its own (`lineage[last]`). */
export function inheritGenome(id: string, lineage: string[], mutation = MUTATION): GlyphGenome {
  const line = [...lineage, id];
  const rootId = line[0];
  const start = seededStream("gen-eigen", rootId);
  let genes = Array.from({ length: GENE_COUNT }, () => start());
  let drift = 0;
  for (const member of line.slice(1)) {
    const nudge = seededStream("mut-eigen", member);
    genes = genes.map((gene, i) => clamp(gene + (nudge() - 0.5) * 2 * mutation * geneFreedom(i)));
    drift += (nudge() - 0.5) * mutation;
  }
  return { genes, rootId, family: seededStream("hue", rootId)(), drift };
}

/** The sweep's reach moves a little less than the matrix offsets. */
function geneFreedom(index: number): number {
  return index === SWEEP_REACH_GENE ? 0.5 : 0.6;
}

function clamp(value: number): number {
  return Math.min(1, Math.max(0, value));
}
