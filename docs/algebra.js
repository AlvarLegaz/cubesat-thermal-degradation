// Álgebra lineal pequeña para el optimizador: QR de Householder y SVD por Jacobi de una cara.
// Las matrices se guardan por columnas: A[j] es la columna j (Float64Array).

/** Factor R (n x n, triangular superior, por filas) de la QR de la matriz m x n dada por columnas. */
export function factorR(columnas) {
  const n = columnas.length;
  const A = columnas.map((c) => Float64Array.from(c));
  const m = A[0].length;
  for (let k = 0; k < n; k++) reflejar(A, k, m, n);
  return Array.from({ length: n }, (_, i) => Float64Array.from({ length: n }, (_, j) => (j >= i ? A[j][i] : 0)));
}

function reflejar(A, k, m, n) {
  const c = A[k];
  let norma = 0;
  for (let i = k; i < m; i++) norma += c[i] * c[i];
  norma = Math.sqrt(norma);
  if (norma === 0) return;
  const alfa = c[k] > 0 ? -norma : norma;
  const v = c.slice(k);
  v[0] -= alfa;
  let vv = 0;
  for (const x of v) vv += x * x;
  if (vv === 0) return;
  for (let j = k; j < n; j++) {
    const col = A[j];
    let s = 0;
    for (let i = 0; i < v.length; i++) s += v[i] * col[k + i];
    const f = 2 * s / vv;
    for (let i = 0; i < v.length; i++) col[k + i] -= f * v[i];
  }
}

/** SVD de una matriz pequeña (por columnas): valores singulares descendentes s y vectores derechos V (por columnas). */
export function svd(columnas) {
  const n = columnas.length;
  const U = columnas.map((c) => Float64Array.from(c));
  const V = Array.from({ length: n }, (_, j) => Float64Array.from({ length: n }, (_, i) => (i === j ? 1 : 0)));
  for (let barrido = 0; barrido < 60; barrido++) {
    let girado = false;
    for (let p = 0; p < n - 1; p++) for (let q = p + 1; q < n; q++) girado = rotar(U, V, p, q) || girado;
    if (!girado) break;
  }
  const s = U.map(norma);
  const orden = s.map((_, j) => j).sort((a, b) => s[b] - s[a]);
  return { s: orden.map((j) => s[j]), V: orden.map((j) => V[j]) };
}

function rotar(U, V, p, q) {
  const a = producto(U[p], U[p]), b = producto(U[q], U[q]), c = producto(U[p], U[q]);
  if (Math.abs(c) <= 1e-15 * Math.sqrt(a * b) || c === 0) return false;
  const zeta = (b - a) / (2 * c);
  const t = Math.sign(zeta || 1) / (Math.abs(zeta) + Math.sqrt(1 + zeta * zeta));
  const cs = 1 / Math.sqrt(1 + t * t), sn = cs * t;
  for (const M of [U, V]) {
    const x = M[p], y = M[q];
    for (let i = 0; i < x.length; i++) {
      const xi = x[i], yi = y[i];
      x[i] = cs * xi - sn * yi;
      y[i] = sn * xi + cs * yi;
    }
  }
  return true;
}

export function producto(u, v) {
  let s = 0;
  for (let i = 0; i < u.length; i++) s += u[i] * v[i];
  return s;
}

export const norma = (v) => Math.sqrt(producto(v, v));
export const normaInf = (v) => v.reduce((m, x) => Math.max(m, Math.abs(x)), 0);

/** y = R x con R por filas (n x n). */
export function multiplicar(R, x) {
  return R.map((fila) => producto(fila, x));
}
