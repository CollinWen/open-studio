/**
 * Density field: a cloud of points turned into a smooth surface on a grid
 * over the 100 × 100 box, whose contour lines are the glyph. Points are
 * spread onto the grid, softened, taken on a log scale (so faint arms
 * still show) and faded to nothing before the box's edge, so every contour
 * closes inside it.
 *
 * Used by drawGlyph.ts; the lines themselves come from contourLines.ts.
 */

import type { CloudPoint } from "./eigenvalueCloud";

/** A field of (cells + 1) × (cells + 1) values over the box. */
export type Field = Float32Array[];

export function densityField(points: CloudPoint[], cells: number, softenings: number): Field {
  const cell = 100 / cells;
  let field: Field = Array.from({ length: cells + 1 }, () => new Float32Array(cells + 1));
  for (const [x, y, weight] of points) {
    const i = x / cell;
    const j = y / cell;
    const i0 = Math.floor(i);
    const j0 = Math.floor(j);
    if (i0 < 0 || j0 < 0 || i0 >= cells || j0 >= cells) continue;
    const fx = i - i0;
    const fy = j - j0;
    field[j0][i0] += weight * (1 - fx) * (1 - fy);
    field[j0][i0 + 1] += weight * fx * (1 - fy);
    field[j0 + 1][i0] += weight * (1 - fx) * fy;
    field[j0 + 1][i0 + 1] += weight * fx * fy;
  }
  field = soften(field, softenings);
  const scale = (points.length / (cells * cells)) * 0.6;
  return field.map((row, j) => row.map((value, i) => Math.log(1 + value / scale) * edgeFade(i * cell, j * cell)));
}

/** Average each value with its neighbours, `times` times. */
export function soften(field: Field, times: number): Field {
  let current = field;
  for (let time = 0; time < times; time++) {
    const size = current.length;
    const next = current.map((row) => new Float32Array(row.length));
    for (let j = 0; j < size; j++) {
      for (let i = 0; i < size; i++) {
        let sum = 0;
        let weights = 0;
        for (let dj = -1; dj <= 1; dj++) {
          for (let di = -1; di <= 1; di++) {
            const row = current[j + dj];
            if (!row || i + di < 0 || i + di >= size) continue;
            const weight = di && dj ? 0.5 : di || dj ? 1 : 2;
            sum += row[i + di] * weight;
            weights += weight;
          }
        }
        next[j][i] = sum / weights;
      }
    }
    current = next;
  }
  return current;
}

export function largestValue(field: Field): number {
  let largest = 0;
  for (const row of field) for (const value of row) if (value > largest) largest = value;
  return largest;
}

/** 1 in the middle of the box, easing to 0 before its edge. */
function edgeFade(x: number, y: number): number {
  const r = Math.hypot((x - 50) / 45, (y - 50) / 45);
  if (r < 0.72) return 1;
  if (r >= 1) return 0;
  const t = (1 - r) / 0.28;
  return t * t * (3 - 2 * t);
}
