// Estadística de la tendencia: pendiente de log(cociente) frente al tiempo (años), IC95 por bootstrap de
// bloques (se remuestrean tramos enteros) y degradación mínima detectable.
import { MODOS, mediana } from './entorno.js';

export const ANIO = 365.25 * 86400;

/** Generador pseudoaleatorio con semilla (mulberry32): mismo resultado en cada ejecución. */
export function generador(semilla) {
  let a = semilla >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Pendiente por mínimos cuadrados ordinarios. */
export function pendiente(x, y) {
  const n = x.length;
  if (n < 2) return NaN;
  const mx = x.reduce((a, b) => a + b, 0) / n;
  const my = y.reduce((a, b) => a + b, 0) / n;
  let sxy = 0, sxx = 0;
  for (let i = 0; i < n; i++) { sxy += (x[i] - mx) * (y[i] - my); sxx += (x[i] - mx) ** 2; }
  return sxx > 0 ? sxy / sxx : NaN;
}

export function desviacion(v) {
  const n = v.length;
  const m = v.reduce((a, b) => a + b, 0) / n;
  return Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / (n - 1));
}

export function cuantil(v, q) {
  const o = Float64Array.from(v).sort();
  const p = q * (o.length - 1);
  const i = Math.floor(p);
  return i + 1 < o.length ? o[i] + (p - i) * (o[i + 1] - o[i]) : o[i];
}

/** Bootstrap de bloques de la pendiente: remuestrea bloques enteros con reemplazo. puntos: [{x, y, bloque}].
 *  Devuelve { ic: [p2,5; p97,5], se: desviación típica de las pendientes remuestreadas }. */
export function bootstrapBloques(puntos, n = 1000, semilla = 12345) {
  const grupos = agrupar(puntos);
  const azar = generador(semilla);
  const pendientes = [];
  for (let b = 0; b < n; b++) {
    const xs = [], ys = [];
    for (let k = 0; k < grupos.length; k++) {
      const g = grupos[Math.floor(azar() * grupos.length)];
      for (const p of g) { xs.push(p.x); ys.push(p.y); }
    }
    const m = pendiente(xs, ys);
    if (Number.isFinite(m)) pendientes.push(m);
  }
  if (pendientes.length < 2) return { ic: [NaN, NaN], se: NaN };
  return { ic: [cuantil(pendientes, 0.025), cuantil(pendientes, 0.975)], se: desviacion(pendientes) };
}

function agrupar(puntos) {
  const mapa = new Map();
  for (const p of puntos) {
    if (!mapa.has(p.bloque)) mapa.set(p.bloque, []);
    mapa.get(p.bloque).push(p);
  }
  return [...mapa.values()];
}

/** Mes natural (UTC) de un instante en segundos Unix: los bloques del bootstrap, como en el artículo. */
export function mesNatural(tAbs) {
  const d = new Date(tAbs * 1000);
  return d.getUTCFullYear() * 12 + d.getUTCMonth();
}

/** Resumen por modo: ventanas, mediana de RMSE y cociente, tendencia %/año e IC95. */
export function resumir(filas, opciones = {}) {
  const tMin = Math.min(...filas.map((f) => f.t0));
  return MODOS.map((modo) => {
    const g = filas.filter((f) => f.modelo === modo && Number.isFinite(f.cociente) && f.cociente > 0);
    const puntos = g.map((f) => ({ x: (f.t0 - tMin) / ANIO, y: Math.log(f.cociente), bloque: mesNatural(f.t0) }));
    const m = pendiente(puntos.map((p) => p.x), puntos.map((p) => p.y));
    const { ic, se } = bootstrapBloques(puntos, opciones.remuestras ?? 2000, opciones.semilla ?? 12345);
    return {
      modo, ventanas: g.length, rmse: mediana(g.map((f) => f.rmse_caras)), cociente: mediana(g.map((f) => f.cociente)),
      tendencia: 100 * m, ic: ic.map((v) => 100 * v), se: 100 * se, recta: { tMin, pendiente: m, ordenada: ordenada(puntos, m) },
    };
  });
}

function ordenada(puntos, m) {
  const n = puntos.length;
  if (!n) return NaN;
  return puntos.reduce((a, p) => a + p.y - m * p.x, 0) / n;
}

/** Degradación mínima detectable (%/año) con el modo 'completo', nivel 5 % bilateral y potencia 80 %:
 *  r_min = (z_0,975 + z_0,8)·SE ≈ 2,8·SE, con el SE del bootstrap por meses naturales, que tiene en cuenta
 *  que los errores de ventanas próximas están correlacionados (Ec. de r_min del artículo). resumen: salida de resumir. */
export const Z_NIVEL = 1.959964, Z_POTENCIA = 0.841621;
export function minimaDetectable(resumen) {
  const c = resumen.find((r) => r.modo === 'completo');
  return c && Number.isFinite(c.se) ? (Z_NIVEL + Z_POTENCIA) * c.se : NaN;
}
