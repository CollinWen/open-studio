/**
 * Eigenvalues of a small real matrix: its characteristic polynomial
 * (Faddeev–LeVerrier), then that polynomial's roots, found together
 * (Durand–Kerner). Roots are complex: [real, imaginary].
 *
 * The roots are improved in place, so a sweep of slowly changing matrices
 * can start each one from the last one's answer and need few steps.
 * Used by eigenvalueCloud.ts.
 */

export type Complex = [number, number];

/** Coefficients c[0..n] of det(λI − A), c[n] = 1. */
export function characteristicPolynomial(matrix: number[][]): number[] {
  const n = matrix.length;
  const coefficients = new Array(n + 1).fill(0);
  coefficients[n] = 1;
  let m = matrix.map((row) => row.map(() => 0));
  for (let k = 1; k <= n; k++) {
    const next = matrix.map((row) =>
      row.map((_, j) => row.reduce((sum, value, inner) => sum + value * m[inner][j], 0)),
    );
    for (let i = 0; i < n; i++) next[i][i] += coefficients[n - k + 1];
    m = next;
    let trace = 0;
    for (let i = 0; i < n; i++) for (let inner = 0; inner < n; inner++) trace += matrix[i][inner] * m[inner][i];
    coefficients[n - k] = -trace / k;
  }
  return coefficients;
}

/** Improve `roots` (one per degree) towards the roots of the polynomial, `steps` times. */
export function refineRoots(coefficients: number[], roots: Complex[], steps: number): void {
  const n = roots.length;
  for (let step = 0; step < steps; step++) {
    for (let i = 0; i < n; i++) {
      const [zr, zi] = roots[i];
      let pr = 1;
      let pi = 0;
      for (let k = n - 1; k >= 0; k--) {
        const r = pr * zr - pi * zi + coefficients[k];
        pi = pr * zi + pi * zr;
        pr = r;
      }
      let qr = 1;
      let qi = 0;
      for (let j = 0; j < n; j++) {
        if (j === i) continue;
        const dr = zr - roots[j][0];
        const di = zi - roots[j][1];
        const r = qr * dr - qi * di;
        qi = qr * di + qi * dr;
        qr = r;
      }
      const denominator = qr * qr + qi * qi || 1e-12;
      roots[i][0] -= (pr * qr + pi * qi) / denominator;
      roots[i][1] -= (pi * qr - pr * qi) / denominator;
    }
  }
}

/** A starting guess for n roots: spread round a circle, off the real line. */
export function startingRoots(n: number): Complex[] {
  return Array.from({ length: n }, (_, k) => [Math.cos(k * 2.4 + 0.3) * 1.3, Math.sin(k * 2.4 + 0.3) * 1.3]);
}
