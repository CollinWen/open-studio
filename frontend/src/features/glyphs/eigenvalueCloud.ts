/**
 * Eigenvalue cloud: the points a glyph is drawn from. A genome builds a
 * small matrix (a whole-number skeleton of −1, 0 and 1, fixed by the top
 * lead's id, plus a small offset on every entry from the genes); two of its
 * entries sweep a grid of values, and every eigenvalue of every matrix in
 * the sweep is one point. Fitted into a 100 × 100 box, turned upright so
 * the real axis runs top to bottom and the cloud is mirrored left to right.
 * Clouds are kept once worked out (each takes a few milliseconds).
 *
 * After the Eigenfish idea. Used by drawGlyph.ts.
 */

import { characteristicPolynomial, refineRoots, startingRoots, type Complex } from "./eigenvalues";
import { inheritGenome, SWEEP_REACH_GENE, type GlyphGenome } from "./glyphGenome";
import { MATRIX_SIZE, MUTATION, SWEEP_STEPS } from "./glyphSettings";
import { seededStream } from "./seededRandom";

/** One eigenvalue in the box: x, y and its weight (real ones count less: they pile up on one line). */
export type CloudPoint = [number, number, number];

/** How many skeletons a lead may try before settling for a flat one. */
const SKELETON_TRIES = 8;

const sweeps = new Map<string, ReturnType<typeof sweep>>();

/**
 * The cloud of `id`, its leads from the top one down to its own, with the
 * genome it was drawn from. A cloud that is nearly all real eigenvalues is
 * only a sliver, so: the top lead keeps the first skeleton that isn't flat
 * for it (and its cohort follows, so they keep one body), and a member
 * whose own mutation flattens it mutates less, staying nearer its lead.
 */
export function glyphCloud(id: string, lineage: string[]): { genome: GlyphGenome; points: CloudPoint[] } {
  const skeleton = leadSkeleton(lineage[0] ?? id);
  let genome = inheritGenome(id, lineage);
  for (const gentler of [0.5, 0.25, 0]) {
    if (!cachedSweep(genome, skeleton).flat) break;
    genome = inheritGenome(id, lineage, MUTATION * gentler);
  }
  return { genome, points: cachedSweep(genome, skeleton).points };
}

function leadSkeleton(rootId: string): number {
  const lead = inheritGenome(rootId, []);
  for (let skeleton = 0; skeleton < SKELETON_TRIES; skeleton++) if (!cachedSweep(lead, skeleton).flat) return skeleton;
  return 0;
}

function cachedSweep(genome: GlyphGenome, skeleton: number) {
  const key = `${genome.rootId}|${skeleton}|${genome.genes.join(",")}`;
  let found = sweeps.get(key);
  if (!found) {
    found = sweep(genome, SWEEP_STEPS, skeleton);
    sweeps.set(key, found);
  }
  return found;
}

function sweep(genome: GlyphGenome, steps: number, skeleton: number) {
  const n = MATRIX_SIZE;
  const random = seededStream(`struct-eigen${skeleton || ""}`, genome.rootId);
  const base: number[][] = [];
  const cells: [number, number][] = [];
  for (let i = 0; i < n; i++) {
    base[i] = [];
    for (let j = 0; j < n; j++) {
      const roll = random();
      base[i][j] = roll < 0.3 ? -1 : roll < 0.62 ? 0 : 1;
      cells.push([i, j]);
    }
  }
  const takeCell = () => cells.splice(Math.floor(random() * cells.length), 1)[0];
  const [first, second] = [takeCell(), takeCell()];
  const matrix = base.map((row, i) => row.map((value, j) => value + (genome.genes[i * n + j] - 0.5) * 0.9));
  const reach = 1.2 + genome.genes[SWEEP_REACH_GENE] * 2.4;

  const raw: CloudPoint[] = [];
  const roots: Complex[] = startingRoots(n);
  for (let a = 0; a < steps; a++) {
    for (let step = 0; step < steps; step++) {
      // Back and forth, so each matrix is a small step from the last and its roots a good start.
      const b = a % 2 ? steps - 1 - step : step;
      matrix[first[0]][first[1]] = (a / (steps - 1) - 0.5) * 2 * reach;
      matrix[second[0]][second[1]] = (b / (steps - 1) - 0.5) * 2 * reach;
      refineRoots(characteristicPolynomial(matrix), roots, a + step === 0 ? 60 : 7);
      for (const [re, im] of roots) if (isFinite(re) && isFinite(im)) raw.push([re, im, Math.abs(im) < 1e-3 ? 0.25 : 1]);
    }
  }
  return fitIntoBox(raw);
}

/** Scale the cloud's complex points into the box with room round them; turn it upright. */
function fitIntoBox(raw: CloudPoint[]) {
  const complex = raw.filter((point) => point[2] === 1);
  const fitted = complex.length > raw.length * 0.15 ? complex : raw;
  const quantile = (values: number[], q: number) => values[Math.floor(q * (values.length - 1))];
  const res = fitted.map((point) => point[0]).sort((a, b) => a - b);
  const ims = fitted.map((point) => point[1]).sort((a, b) => a - b);
  const [re0, re1, im0, im1] = [quantile(res, 0.015), quantile(res, 0.985), quantile(ims, 0.015), quantile(ims, 0.985)];
  const scaleRe = 58 / Math.max(1e-6, re1 - re0);
  const scaleIm = 58 / Math.max(1e-6, im1 - im0);
  const even = Math.min(scaleRe, scaleIm);
  const [kRe, kIm] = [Math.min(scaleRe, even * 1.7), Math.min(scaleIm, even * 1.7)];
  const [midRe, midIm] = [(re0 + re1) / 2, (im0 + im1) / 2];
  return {
    points: raw.map(([re, im, weight]): CloudPoint => [50 + (im - midIm) * kIm, 50 - (re - midRe) * kRe, weight]),
    flat: complex.length < raw.length * 0.15 || im1 - im0 < 0.12 * (re1 - re0),
  };
}
