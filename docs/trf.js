// Mínimos cuadrados con cotas: Levenberg-Marquardt con región de confianza y escalado de Coleman-Li
// ("Trust Region Reflective"), port del método por defecto de scipy.optimize.least_squares
// (tr_solver='exact', x_scale=1, ftol=xtol=gtol=1e-8). Jacobiano por diferencias hacia delante con
// paso relativo diff_step; max_nfev cuenta solo las evaluaciones fuera del jacobiano (como scipy).
import { factorR, multiplicar, norma, normaInf, producto, svd } from './algebra.js';

const EPS = 2.220446049250313e-16;
const TOL = 1e-8;

/* ---------- jacobiano ---------- */

function pasoAbsoluto(x, rel) {
  const signo = x >= 0 ? 1 : -1;
  const h = rel * signo * Math.abs(x);
  return x + h - x === 0 ? Math.sqrt(EPS) * signo * Math.max(1, Math.abs(x)) : h;
}

function ajustarPasoACotas(x, h, lo, hi) {
  const abajo = x - lo, arriba = hi - x;
  const cabe = Math.abs(h) <= Math.max(abajo, arriba);
  if (cabe) return x + h < lo || x + h > hi ? -h : h;
  return arriba >= abajo ? arriba : -abajo;
}

/** Jacobiano por columnas (una columna por parámetro). */
export function jacobiano(fun, x, f0, lo, hi, rel = 1e-4) {
  return x.map((xj, j) => {
    const h = ajustarPasoACotas(xj, pasoAbsoluto(xj, rel), lo[j], hi[j]);
    const xp = x.slice();
    xp[j] = xj + h;
    const dx = xp[j] - xj;
    const col = fun(xp);
    for (let i = 0; i < col.length; i++) col[i] = (col[i] - f0[i]) / dx;
    return col;
  });
}

/* ---------- utilidades de cotas (scipy/_lsq/common.py) ---------- */

function escaladoCL(x, g, lo, hi) {
  const v = x.map(() => 1), dv = x.map(() => 0);
  x.forEach((xi, i) => {
    if (g[i] < 0 && Number.isFinite(hi[i])) { v[i] = hi[i] - xi; dv[i] = -1; }
    if (g[i] > 0 && Number.isFinite(lo[i])) { v[i] = xi - lo[i]; dv[i] = 1; }
  });
  return { v, dv };
}

function dentro(x, lo, hi) {
  return x.every((v, i) => v >= lo[i] && v <= hi[i]);
}

/** Paso hasta la cota más cercana a lo largo de s y qué componentes la tocan. */
function pasoHastaCota(x, s, lo, hi) {
  const pasos = s.map((si, i) => (si === 0 ? Infinity : Math.max((lo[i] - x[i]) / si, (hi[i] - x[i]) / si)));
  const min = Math.min(...pasos);
  return { min, toca: pasos.map((p, i) => (p === min ? Math.sign(s[i]) : 0)) };
}

function cortarRegion(x, s, Delta) {
  const a = producto(s, s), b = producto(x, s), c = producto(x, x) - Delta * Delta;
  const d = Math.sqrt(Math.max(b * b - a * c, 0));
  const q = -(b + (b >= 0 ? d : -d));
  const t1 = q / a, t2 = c / q;
  return t1 < t2 ? [t1, t2] : [t2, t1];
}

function siguienteFlotante(a, haciaB) {
  if (a === haciaB) return a;
  const buf = new DataView(new ArrayBuffer(8));
  buf.setFloat64(0, a);
  let bits = buf.getBigInt64(0);
  if (a === 0) return haciaB > 0 ? Number.MIN_VALUE : -Number.MIN_VALUE;
  bits += (haciaB > a) === (a > 0) ? 1n : -1n;
  buf.setBigInt64(0, bits);
  return buf.getFloat64(0);
}

function estrictamenteDentro(x, lo, hi) {
  return x.map((v, i) => {
    let y = v;
    if (v <= lo[i]) y = siguienteFlotante(lo[i], hi[i]);
    else if (v >= hi[i]) y = siguienteFlotante(hi[i], lo[i]);
    return y < lo[i] || y > hi[i] ? 0.5 * (lo[i] + hi[i]) : y;
  });
}

/* ---------- modelo cuadrático en el espacio "hat": 0.5 |R_h s|^2 + 0.5 s' diag s + g_h' s ---------- */

function cuadratica(Rh, gh, diag, s) {
  const Js = multiplicar(Rh, s);
  return 0.5 * (producto(Js, Js) + s.reduce((a, si, i) => a + si * diag[i] * si, 0)) + producto(s, gh);
}

function cuadratica1d(Rh, gh, diag, s, s0) {
  const v = multiplicar(Rh, s);
  const a = 0.5 * (producto(v, v) + s.reduce((acc, si, i) => acc + si * diag[i] * si, 0));
  let b = producto(gh, s);
  if (!s0) return { a, b, c: 0 };
  const u = multiplicar(Rh, s0);
  b += producto(u, v) + s0.reduce((acc, si, i) => acc + si * diag[i] * s[i], 0);
  const c = 0.5 * producto(u, u) + producto(gh, s0) + 0.5 * s0.reduce((acc, si, i) => acc + si * diag[i] * si, 0);
  return { a, b, c };
}

function minimoCuadratica1d(a, b, lo, hi, c = 0) {
  const ts = [lo, hi];
  if (a !== 0) { const ext = -0.5 * b / a; if (lo < ext && ext < hi) ts.push(ext); }
  let mejor = { t: ts[0], y: Infinity };
  for (const t of ts) { const y = t * (a * t + b) + c; if (y < mejor.y) mejor = { t, y }; }
  return mejor;
}

/* ---------- subproblema de región de confianza (Moré), sobre la SVD de J aumentada ---------- */

function resolverRegion(m, s, V, suf, Delta, alfaInicial) {
  const n = s.length;
  const paso = (alfa) => {
    const coef = suf.map((x, i) => x / (s[i] * s[i] + alfa));
    return Array.from({ length: n }, (_, k) => -V.reduce((acc, col, i) => acc + col[k] * coef[i], 0));
  };
  const phi = (alfa) => {
    const den = s.map((si) => si * si + alfa);
    const pn = Math.sqrt(suf.reduce((a, x, i) => a + (x / den[i]) ** 2, 0));
    return { f: pn - Delta, d: -suf.reduce((a, x, i) => a + x * x / den[i] ** 3, 0) / pn };
  };
  const rangoCompleto = s[n - 1] > EPS * m * s[0];
  if (rangoCompleto) {
    const p = paso(0);
    if (norma(p) <= Delta) return { p, alfa: 0 };
  }
  let alto = norma(suf) / Delta;
  let bajo = 0;
  if (rangoCompleto) { const r = phi(0); bajo = -r.f / r.d; }
  const reinicio = () => Math.max(0.001 * alto, Math.sqrt(bajo * alto));
  let alfa = !rangoCompleto && alfaInicial === 0 ? reinicio() : alfaInicial;
  for (let it = 0; it < 10; it++) {
    if (alfa < bajo || alfa > alto) alfa = reinicio();
    const r = phi(alfa);
    if (r.f < 0) alto = alfa;
    const cociente = r.f / r.d;
    bajo = Math.max(bajo, alfa - cociente);
    alfa -= (r.f + Delta) * cociente / Delta;
    if (Math.abs(r.f) < 0.01 * Delta) break;
  }
  const p = paso(alfa);
  const k = Delta / norma(p);
  return { p: p.map((x) => x * k), alfa };
}

/* ---------- elección del paso: región de confianza, reflejado o gradiente ---------- */

function elegirPaso(x, Rh, diag, gh, p, ph, d, Delta, lo, hi, theta) {
  if (dentro(x.map((v, i) => v + p[i]), lo, hi)) return { paso: p, pasoH: ph, pred: -cuadratica(Rh, gh, diag, ph) };
  const { min: zancada, toca } = pasoHastaCota(x, p, lo, hi);
  let rh = ph.map((v, i) => (toca[i] ? -v : v));
  let r = rh.map((v, i) => v * d[i]);
  p = p.map((v) => v * zancada); ph = ph.map((v) => v * zancada);
  const xCota = x.map((v, i) => v + p[i]);
  const hastaRegion = cortarRegion(ph, rh, Delta)[1];
  const hastaCota = pasoHastaCota(xCota, r, lo, hi).min;
  let rZ = Math.min(hastaCota, hastaRegion), rValor = Infinity;
  if (rZ > 0) {
    const q = cuadratica1d(Rh, gh, diag, rh, ph);
    const rBajo = (1 - theta) * zancada / rZ;
    const rAlto = rZ === hastaCota ? theta * hastaCota : hastaRegion;
    const m = minimoCuadratica1d(q.a, q.b, rBajo, rAlto, q.c);
    rZ = m.t; rValor = m.y;
    rh = rh.map((v, i) => v * rZ + ph[i]);
    r = rh.map((v, i) => v * d[i]);
  }
  p = p.map((v) => v * theta); ph = ph.map((v) => v * theta);
  const pValor = cuadratica(Rh, gh, diag, ph);
  let agh = gh.map((v) => -v);
  let ag = agh.map((v, i) => v * d[i]);
  const aRegion = Delta / norma(agh);
  const aCota = pasoHastaCota(x, ag, lo, hi).min;
  const q = cuadratica1d(Rh, gh, diag, agh);
  const a = minimoCuadratica1d(q.a, q.b, 0, aCota < aRegion ? theta * aCota : aRegion);
  agh = agh.map((v) => v * a.t); ag = ag.map((v) => v * a.t);
  if (pValor < rValor && pValor < a.y) return { paso: p, pasoH: ph, pred: -pValor };
  if (rValor < pValor && rValor < a.y) return { paso: r, pasoH: rh, pred: -rValor };
  return { paso: ag, pasoH: agh, pred: -a.y };
}

function actualizarRadio(Delta, real, pred, normaPaso, tocaBorde) {
  let ratio;
  if (pred > 0) ratio = real / pred;
  else ratio = pred === real && real === 0 ? 1 : 0;
  if (ratio < 0.25) Delta = 0.25 * normaPaso;
  else if (ratio > 0.75 && tocaBorde) Delta *= 2;
  return { Delta, ratio };
}

function terminado(dF, F, dxNorma, xNorma, ratio) {
  return (dF < TOL * F && ratio > 0.25) || dxNorma < TOL * (TOL + xNorma);
}

/* ---------- bucle principal ---------- */

function cuadradoMedio(f) { return 0.5 * producto(f, f); }

function estadoEn(fun, x, f, lo, hi, rel) {
  const J = jacobiano(fun, x, f, lo, hi, rel);
  return { x, f, coste: cuadradoMedio(f), g: J.map((c) => producto(c, f)), R: factorR(J), m: f.length };
}

/** Problema en el espacio "hat" del punto actual: escalado, SVD de la J aumentada y gradiente. */
function espacioHat(e, lo, hi) {
  const { v, dv } = escaladoCL(e.x, e.g, lo, hi);
  const d = v.map(Math.sqrt);
  const diag = e.g.map((gi, i) => gi * dv[i]);
  const gh = e.g.map((gi, i) => gi * d[i]);
  const Rh = e.R.map((fila) => Float64Array.from(fila, (r, j) => r * d[j]));
  const n = d.length;
  const aumentada = d.map((_, j) => Float64Array.from({ length: 2 * n }, (_, i) => (i < n ? Rh[i][j] : i - n === j ? Math.sqrt(diag[j]) : 0)));
  const { s, V } = svd(aumentada);
  const suf = V.map((col) => producto(col, gh));
  return { d, diag, gh, Rh, s, V, suf, gNorma: normaInf(e.g.map((gi, i) => gi * v[i])) };
}

/** Minimiza 0.5|fun(x)|^2 con lo <= x <= hi. Devuelve { x, f, coste, nfev }. */
export function minimizar(fun, x0, lo, hi, opciones = {}) {
  const maxNfev = opciones.maxNfev ?? 500, rel = opciones.diffStep ?? 1e-4;
  let e = estadoEn(fun, x0.slice(), fun(x0), lo, hi, rel);
  let nfev = 1, alfa = 0;
  const v0 = escaladoCL(e.x, e.g, lo, hi).v;
  let Delta = norma(x0.map((xi, i) => xi / Math.sqrt(v0[i]))) || 1;
  for (;;) {
    const H = espacioHat(e, lo, hi);
    if (H.gNorma < TOL || nfev >= maxNfev) break;
    const theta = Math.max(0.995, 1 - H.gNorma);
    let real = -1, fin = false, nuevo = null;
    while (real <= 0 && nfev < maxNfev) {
      const r = resolverRegion(e.m, H.s, H.V, H.suf, Delta, alfa);
      alfa = r.alfa;
      const p = r.p.map((v, i) => v * H.d[i]);
      const paso = elegirPaso(e.x, H.Rh, H.diag, H.gh, p, r.p, H.d, Delta, lo, hi, theta);
      const xn = estrictamenteDentro(e.x.map((v, i) => v + paso.paso[i]), lo, hi);
      const fn = fun(xn); nfev++;
      const normaH = norma(paso.pasoH);
      if (!fn.every(Number.isFinite)) { Delta = 0.25 * normaH; continue; }
      const costeN = cuadradoMedio(fn);
      real = e.coste - costeN;
      const radio = actualizarRadio(Delta, real, paso.pred, normaH, normaH > 0.95 * Delta);
      nuevo = { x: xn, f: fn };
      fin = terminado(real, e.coste, norma(paso.paso), norma(e.x), radio.ratio);
      if (fin) break;
      alfa *= Delta / radio.Delta;
      Delta = radio.Delta;
    }
    if (real > 0) e = estadoEn(fun, nuevo.x, nuevo.f, lo, hi, rel);
    if (fin) break;
  }
  return { x: e.x, f: e.f, coste: e.coste, nfev };
}
