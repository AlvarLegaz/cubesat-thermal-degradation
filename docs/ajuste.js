// Ajuste de una ventana: 7 theta + retraso del termistor, en logaritmos y con cotas (como E2_iluminacion.py),
// por mínimos cuadrados con el optimizador de trf.js (scipy least_squares, diff_step=1e-4, max_nfev=500).
import { iluminacion, simular2Nodos, thetaLiteratura } from './modelo.js';
import { cargas } from './entorno.js';
import { minimizar } from './trf.js';

const LIT = thetaLiteratura();
export const X0 = [...LIT.map(Math.log), Math.log(100)];
export const LO = [...X0.slice(0, 7).map((x) => x - 3), Math.log(1)];
// Con RK4 no hace falta la cota de estabilidad de Euler en theta_Gs y theta_Ges: ±3 en logaritmo para todos (ajuste_rk4.py).
export const HI = [...X0.slice(0, 7).map((x) => x + 3), Math.log(3000)];
export const NOMBRES = ['theta_alpha', 'theta_eps', 'theta_G', 'theta_Gs', 'theta_Qe', 'theta_Ge', 'theta_Ges'];

/** Residuos (modelo - medida), por filas n x 6; los no finitos valen 1e3 (como en Python). */
export function crearResiduos(w, s, qAlb, F, fs) {
  const n = w.t.length;
  const Y = new Float64Array(n * 6);
  for (let k = 0; k < n; k++) {
    for (let i = 0; i < 5; i++) Y[k * 6 + i] = w.T[i][k];
    Y[k * 6 + 5] = w.Tint[k];
  }
  const T0 = [0, 1, 2, 3, 4].map((i) => w.T[i][0]);
  T0.push(T0.reduce((a, b) => a + b, 0) / 5);
  const sim = new Float64Array(n * 6);
  return (x) => {
    simular2Nodos(w.tRel, s, qAlb, F, T0, w.Tint[0], x.slice(0, 7).map(Math.exp), Math.exp(x[7]), sim, fs);
    const r = new Float64Array(n * 6);
    for (let j = 0; j < r.length; j++) {
      const d = sim[j] - Y[j];
      r[j] = Number.isFinite(d) ? d : 1e3;
    }
    return r;
  };
}

/** RMSE de las 5 caras a partir de los residuos n x 6. */
function rmseCaras(r) {
  let s = 0, n = 0;
  for (let j = 0; j < r.length; j++) if (j % 6 !== 5) { s += r[j] * r[j]; n++; }
  return Math.sqrt(s / n);
}

/** Ajusta una ventana con un modo de entorno. w: {t (abs), sol, T, Tint}; ent: entorno; devuelve una fila. */
export function ajustarVentana(w, ent, modo, opciones = {}) {
  const tRel = Float64Array.from(w.t, (v) => v - w.t[0]);
  const { s, e } = iluminacion(w.sol, opciones.umbral ?? 122);
  const { qAlb, F, fs } = cargas(ent, w.t, e, modo);
  const fun = crearResiduos({ ...w, tRel }, s, qAlb, F, fs);
  const x0 = X0.map((x, j) => Math.min(Math.max(x, LO[j] + 1e-9), HI[j] - 1e-9));
  const sol = minimizar(fun, x0, LO, HI, { maxNfev: opciones.maxEval ?? 500, diffStep: 1e-4 });
  return filaResultado(w, modo, sol);
}

function filaResultado(w, modo, sol) {
  const th = sol.x.slice(0, 7).map(Math.exp);
  const fila = { t0: w.t[0], tramo: w.tramo, modelo: modo, n: w.t.length, cociente: th[0] / th[1], rmse_caras: rmseCaras(sol.f) };
  NOMBRES.forEach((k, j) => { fila[k] = th[j]; });
  fila.tau_s = Math.exp(sol.x[7]);
  fila.nfev = sol.nfev;
  return fila;
}
