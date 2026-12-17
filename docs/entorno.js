// Entorno orbital deducido solo de la telemetría (port de entorno.py): eclipses -> periodo -> altitud,
// duración del eclipse -> |beta|, centro del eclipse -> fase orbital; y cargas de albedo e IR por modo.
import { iluminacion } from './modelo.js';

export const R_T = 6378.137;        // km
export const MU = 398600.4418;      // km^3/s^2
export const ORBITA_NOMINAL = 5460; // s, 91 min
const DIA = 86400;

export function altitudDePeriodo(P) {
  return Math.cbrt(MU * (P / (2 * Math.PI)) ** 2) - R_T;
}

export function factorVista(h) {
  return (1 - Math.sqrt(1 - (R_T / (R_T + h)) ** 2)) / 2;
}

export function duracionEclipse(beta, h) {
  const a = R_T + h;
  const P = 2 * Math.PI * Math.sqrt(a ** 3 / MU);
  const x = Math.sqrt(h * h + 2 * R_T * h) / (a * Math.cos(beta));
  return x < 1 ? Math.acos(Math.min(Math.max(x, -1), 1)) / Math.PI * P : 0;
}

export function betaDeDuracion(d, h) {
  const b = Array.from({ length: 1501 }, (_, i) => (75 * i / 1500) * Math.PI / 180);
  const menosTab = b.map((x) => -duracionEclipse(x, h));
  return interp(-d, menosTab, b);
}

/** Como numpy.interp: xp creciente, extremos constantes. */
export function interp(x, xp, fp) {
  const n = xp.length;
  if (!(x >= xp[0])) return x < xp[0] ? fp[0] : NaN;
  if (x >= xp[n - 1]) return fp[n - 1];
  let lo = 0, hi = n - 1;                       // xp[lo] <= x < xp[hi]
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1;
    if (xp[m] <= x) lo = m; else hi = m;
  }
  const dx = xp[hi] - xp[lo];
  return dx > 0 ? fp[lo] + (x - xp[lo]) * (fp[hi] - fp[lo]) / dx : fp[lo];
}

/** Eclipses completos dentro de un tramo continuo. Devuelve [{tramo, tc, dur}]. */
function eclipsesDeTramo(tramo, t, e) {
  const filas = [];
  const ini = [], fin = [];
  for (let k = 1; k < e.length; k++) {
    const d = (e[k] === 0 ? 1 : 0) - (e[k - 1] === 0 ? 1 : 0);
    if (d === 1) ini.push(k);
    else if (d === -1) fin.push(k);
  }
  for (const i0 of ini) {
    const f = fin.find((x) => x > i0);
    if (f === undefined) break;
    const ta = 0.5 * (t[i0 - 1] + t[i0]);
    const tb = 0.5 * (t[f - 1] + t[f]);
    filas.push({ tramo, tc: 0.5 * (ta + tb), dur: tb - ta });
  }
  return filas;
}

/** Periodo de cada eclipse a partir del anterior del mismo tramo (1 a 3 órbitas de separación). */
function periodosDeEventos(ev) {
  return ev.map((x, i) => {
    if (i === 0 || ev[i - 1].tramo !== x.tramo) return NaN;
    const dtc = x.tc - ev[i - 1].tc;
    const n = redondeoPar(dtc / ORBITA_NOMINAL);
    const P = n >= 1 && n <= 3 ? dtc / n : NaN;
    return P >= 5300 && P <= 5600 ? P : NaN;
  });
}

function redondeoPar(x) {
  const r = Math.round(x);
  return Math.abs(x % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r;
}

/** Mediana móvil centrada en el tiempo (como pandas rolling('XD', center=True, min_periods)). */
export function medianaMovil(tiempos, valores, ancho, minimo) {
  const n = tiempos.length;
  const sal = new Float64Array(n);
  let a = 0, b = 0;
  for (let i = 0; i < n; i++) {
    while (tiempos[a] <= tiempos[i] - ancho / 2) a++;
    while (b < n && tiempos[b] <= tiempos[i] + ancho / 2) b++;
    const vals = [];
    for (let j = a; j < b; j++) if (!Number.isNaN(valores[j])) vals.push(valores[j]);
    sal[i] = vals.length >= minimo ? mediana(vals) : NaN;
  }
  return sal;
}

export function mediana(v) {
  const o = Float64Array.from(v).sort();
  const n = o.length;
  if (!n) return NaN;
  return n % 2 ? o[(n - 1) / 2] : 0.5 * (o[n / 2 - 1] + o[n / 2]);
}

/** Rellena NaN interpolando por posición (pandas interpolate(limit_direction='both')). */
export function rellenarLineal(v) {
  const idx = [], val = [];
  v.forEach((x, i) => { if (!Number.isNaN(x)) { idx.push(i); val.push(x); } });
  if (!idx.length) return Float64Array.from(v);
  return Float64Array.from(v, (x, i) => (Number.isNaN(x) ? interp(i, idx, val) : x));
}

/** Detecta los eclipses en todos los tramos (>= 200 muestras) y deduce P, h y |beta|.
 *  datos: { t: Float64Array, sol: 6 Float64Array, tramos: [{ini, fin}] }. */
export function eventos(datos, umbral = 122) {
  let ev = [];
  datos.tramos.forEach((tr, j) => {
    if (tr.fin - tr.ini < 200) return;
    const t = datos.t.subarray(tr.ini, tr.fin);
    const { e } = iluminacion(datos.sol.map((c) => c.subarray(tr.ini, tr.fin)), umbral);
    ev.push(...eclipsesDeTramo(j, t, e));
  });
  ev = ev.filter((x) => x.dur > 600 && x.dur < 2700).sort((x, y) => x.tc - y.tc);
  const tc = ev.map((x) => x.tc);
  const pEvento = periodosDeEventos(ev);
  const P = rellenarLineal(medianaMovil(tc, pEvento, 3 * DIA, 5));
  return ev.map((x, i) => {
    const h = altitudDePeriodo(P[i]);
    return { ...x, pEvento: pEvento[i], P: P[i], h, beta: betaDeDuracion(x.dur, h) };
  });
}

/** Interpolador de h, beta (suavizado 1 día) y fase orbital a partir de los eventos. */
export function crearEntorno(ev) {
  const tc = Float64Array.from(ev, (x) => x.tc);
  const betaCruda = Float64Array.from(ev, (x) => x.beta);
  const beta = medianaMovil(tc, betaCruda, DIA, 3).map((b, i) => (Number.isNaN(b) ? betaCruda[i] : b));
  return { tc, P: Float64Array.from(ev, (x) => x.P), h: Float64Array.from(ev, (x) => x.h), beta };
}

/** Busca el primer índice con tc[k] >= x (numpy.searchsorted, lado izquierdo). */
function buscarIzquierda(tc, x) {
  let lo = 0, hi = tc.length;
  while (lo < hi) {
    const m = (lo + hi) >> 1;
    if (tc[m] < x) lo = m + 1; else hi = m;
  }
  return lo;
}

/** h (km), beta (rad), fase u (rad) y si la fase es fiable en el instante tAbs (s Unix). */
export function entornoEn(ent, tAbs) {
  const { tc } = ent;
  const h = interp(tAbs, tc, ent.h);
  const beta = interp(tAbs, tc, ent.beta);
  const P = interp(tAbs, tc, ent.P);
  const k = Math.min(Math.max(buscarIzquierda(tc, tAbs), 1), tc.length - 1);
  const cerca = Math.abs(tAbs - tc[k - 1]) < Math.abs(tAbs - tc[k]) ? tc[k - 1] : tc[k];
  const u = Math.PI + 2 * Math.PI * (tAbs - cerca) / P;
  return { h, beta, u, fiable: Math.abs(tAbs - cerca) < DIA };
}

export const MODOS = ['fijo', 'altitud', 'completo'];

/** Factor de albedo (multiplica a S0) y factor de vista F para el IR, por muestra.
 *  'fijo': F = 0.33; 'altitud': F(h); 'completo': F(h) y albedo según el ángulo cenital solar. */
export function cargas(ent, tAbs, e, modo = 'completo', albedo = 0.30) {
  const n = tAbs.length;
  const qAlb = new Float64Array(n);
  const F = new Float64Array(n);
  const fs = new Float64Array(n);
  for (let k = 0; k < n; k++) {
    const r = cargaMuestra(ent, tAbs[k], e[k], modo, albedo);
    qAlb[k] = r.qAlb;
    F[k] = r.F;
    fs[k] = modo === 'fijo' ? 1 : factorSol(tAbs[k]);   // el entorno fijo supone S = S0 todo el año
  }
  return { qAlb, F, fs };
}

/** Irradiancia solar relativa a S0 = 1/r², con r = 1 − e cos M (e = 0,01671, perihelio el 4 de enero),
 *  como factor_sol de entorno.py. tAbs en segundos Unix. */
export function factorSol(tAbs) {
  const d = new Date(tAbs * 1000);
  const inicio = Date.UTC(d.getUTCFullYear(), 0, 1);
  const diaDelAnio = Math.floor((tAbs * 1000 - inicio) / 86400000) + 1;
  const M = 2 * Math.PI * (diaDelAnio - 4 + d.getUTCHours() / 24) / 365.256;
  return 1 / (1 - 0.01671 * Math.cos(M)) ** 2;
}

function cargaMuestra(ent, tAbs, e, modo, a) {
  if (modo === 'fijo') return { qAlb: a * 0.33 * e, F: 0.33 };
  const { h, beta, u, fiable } = entornoEn(ent, tAbs);
  const F = factorVista(h);
  if (modo === 'altitud') return { qAlb: a * F * e, F };
  const cpsi = Math.max(Math.cos(beta) * Math.cos(u), 0);
  return { qAlb: fiable ? a * F * cpsi : a * F * e * 2 / Math.PI, F };
}
