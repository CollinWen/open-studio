/**
 * Contour lines: where a field crosses a height, as SVG path data in the
 * 100 × 100 box (marching squares: each grid cell gives at most two short
 * segments, which join into closed lines because the field fades to zero
 * at the box's edge).
 *
 * Used by drawGlyph.ts.
 */

import type { Field } from "./densityField";

/** Which edges of a cell (0 top, 1 right, 2 bottom, 3 left) a line joins, by which corners are above. */
const CELL_SEGMENTS: Record<number, [number, number][]> = {
  1: [[3, 2]], 2: [[2, 1]], 3: [[3, 1]], 4: [[0, 1]], 5: [[0, 3], [2, 1]], 6: [[0, 2]], 7: [[0, 3]],
  8: [[0, 3]], 9: [[0, 2]], 10: [[0, 1], [3, 2]], 11: [[0, 1]], 12: [[3, 1]], 13: [[2, 1]], 14: [[3, 2]],
};

export function contourPath(field: Field, height: number): string {
  const cells = field.length - 1;
  const size = 100 / cells;
  const parts: string[] = [];
  for (let j = 0; j < cells; j++) {
    for (let i = 0; i < cells; i++) {
      const a = field[j][i];
      const b = field[j][i + 1];
      const c = field[j + 1][i + 1];
      const d = field[j + 1][i];
      const corners = (Number(a > height) << 3) | (Number(b > height) << 2) | (Number(c > height) << 1) | Number(d > height);
      const segments = CELL_SEGMENTS[corners];
      if (!segments) continue;
      const x = i * size;
      const y = j * size;
      const edges = [
        [x + (size * (height - a)) / (b - a), y],
        [x + size, y + (size * (height - b)) / (c - b)],
        [x + (size * (height - d)) / (c - d), y + size],
        [x, y + (size * (height - a)) / (d - a)],
      ];
      for (const [from, to] of segments) {
        parts.push(`M${round(edges[from][0])} ${round(edges[from][1])}L${round(edges[to][0])} ${round(edges[to][1])}`);
      }
    }
  }
  return parts.join("");
}

function round(value: number): number {
  return Math.round(value * 10) / 10;
}
