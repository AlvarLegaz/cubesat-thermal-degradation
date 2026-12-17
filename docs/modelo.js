// Modelo térmico del CubeSat: 6 caras + estructura + electrónica (port de modelo_termico.py).
// Sin dependencias del navegador: se usa igual en la página, en los Web Workers y en las pruebas de Node.

export const SIGMA = 5.670374419e-8;
export const S0 = 1361.0;          // W/m2, constante solar
export const A_ALB = 0.30;         // albedo terrestre medio
export const Q_IR = 237.0;         // W/m2, IR terrestre medio
export const F_TIERRA = 0.33;      // factor de vista medio cara-Tierra
export const PARES = [[0, 2], [1, 3], [4, 5]];   // caras opuestas: +X/-X, +Y/-Y, +Z/-Z
export const KELVIN = 273.15;

// Valores "de literatura" del CubeSat 1U y reparto del interior en marco + electrónica.
const LIT = { alpha: 0.78, eta: 0.13, eps: 0.82, A: 0.01, C_f: 45.0, C_int: 600.0, G: 0.05, Q_int: 0.8 };
const C_S = 150.0;
const G_E = 0.10;

export function thetaLiteratura() {
  const C_e = LIT.C_int - C_S;
  return [(LIT.alpha - LIT.eta) * LIT.A / LIT.C_f, LIT.eps * LIT.A / LIT.C_f, LIT.G / LIT.C_f,
    LIT.G / C_S, LIT.Q_int / C_e, G_E / C_e, G_E / C_S];
}

/** Ángulo solar de cada cara a partir de los sensores. sol: Array de 6 Float64Array (cuentas).
 *  Devuelve { s: Array de 6 Float64Array en [0,1], e: Float64Array (1 con sol, 0 en eclipse) }. */
export function iluminacion(sol, umbral = 122) {
  const n = sol[0].length;
  const s = Array.from({ length: 6 }, () => new Float64Array(n));
  const e = new Float64Array(n);
  for (let k = 0; k < n; k++) {
    e[k] = maximoFila(sol, k) >= umbral ? 1 : 0;
    repartirFila(sol, k, s, e[k]);
  }
  return { s, e };
}

function maximoFila(sol, k) {
  let m = -Infinity;
  for (let i = 0; i < 6; i++) if (sol[i][k] > m) m = sol[i][k];
  return m;
}

function repartirFila(sol, k, s, ek) {
  const v = PARES.map(([a, b]) => sol[a][k] - sol[b][k]);
  const norma = Math.hypot(v[0], v[1], v[2]);
  const div = norma > 0 ? norma : 1;
  PARES.forEach(([a, b], j) => {
    const u = v[j] / div;
    s[a][k] = Math.max(u, 0) * ek;
    s[b][k] = Math.max(-u, 0) * ek;
  });
}

export const PASO_MAX = 20;   // s: subpaso máximo de RK4 (error de integración < 0,01 °C, R2_convergencia.py)

/** Simulación de 8 nodos (6 caras, estructura, electrónica) con retraso del termistor tau_s, integrada
 *  con Runge-Kutta de 4.º orden y subpasos de como mucho PASO_MAX s (port de simular_2nodos_rk4).
 *  t (s, relativos), s (6 arrays), qAlb (n) factor de albedo, F (n) factor de vista IR,
 *  fs (n, opcional) irradiancia relativa a S0 (distancia al Sol; por defecto 1).
 *  T0: 6 temperaturas iniciales de cara (°C), Te0: electrónica (°C), th: 7 theta.
 *  salida (opcional): Float64Array(n*6) por filas: 5 caras vistas por el termistor + electrónica (°C). */
export function simular2Nodos(t, s, qAlb, F, T0, Te0, th, tauS, salida, fs) {
  const n = t.length;
  const out = salida || new Float64Array(n * 6);
  const [ta, te, tg, tgs, tqe, tge, tges] = th;
  const T = Float64Array.from(T0, (v) => v + KELVIN);
  const st = { T, Ts: media(T), Te: Te0 + KELVIN };
  const Tf = T.slice(0, 5);
  const qs = new Float64Array(6);
  const k1 = derivadas(), k2 = derivadas(), k3 = derivadas(), k4 = derivadas();
  const tmp = { T: new Float64Array(6), Ts: 0, Te: 0 };
  escribirFila(out, 0, Tf, st.Te);
  for (let k = 0; k < n - 1; k++) {
    const h = t[k + 1] - t[k];
    const ns = Math.max(1, Math.ceil(h / PASO_MAX));
    const hs = h / ns;
    const ir = Q_IR * F[k];
    const sol = S0 * (fs ? fs[k] : 1);
    for (let i = 0; i < 6; i++) qs[i] = sol * (s[i][k] + qAlb[k]);
    const der = (x, d) => {
      let suma = 0;
      for (let i = 0; i < 6; i++) {
        const Ti = x.T[i], dif = x.Ts - Ti;
        suma += dif;
        d.T[i] = ta * qs[i] + te * (ir - SIGMA * Ti * Ti * Ti * Ti) + tg * dif;
      }
      const de = x.Te - x.Ts;
      d.Ts = -tgs * suma + tges * de;
      d.Te = tqe - tge * de;
    };
    const paso = (d, c) => {
      for (let i = 0; i < 6; i++) tmp.T[i] = st.T[i] + c * d.T[i];
      tmp.Ts = st.Ts + c * d.Ts;
      tmp.Te = st.Te + c * d.Te;
      return tmp;
    };
    for (let j = 0; j < ns; j++) {
      der(st, k1);
      der(paso(k1, hs / 2), k2);
      der(paso(k2, hs / 2), k3);
      der(paso(k3, hs), k4);
      for (let i = 0; i < 6; i++) st.T[i] += hs / 6 * (k1.T[i] + 2 * k2.T[i] + 2 * k3.T[i] + k4.T[i]);
      st.Ts += hs / 6 * (k1.Ts + 2 * k2.Ts + 2 * k3.Ts + k4.Ts);
      st.Te += hs / 6 * (k1.Te + 2 * k2.Te + 2 * k3.Te + k4.Te);
    }
    const f = 1 - Math.exp(-h / tauS);
    for (let i = 0; i < 5; i++) Tf[i] += f * (st.T[i] - Tf[i]);
    escribirFila(out, k + 1, Tf, st.Te);
  }
  return out;
}

function derivadas() {
  return { T: new Float64Array(6), Ts: 0, Te: 0 };
}

function media(v) {
  let m = 0;
  for (const x of v) m += x;
  return m / v.length;
}

function escribirFila(out, k, Tf, Te) {
  const b = k * 6;
  for (let i = 0; i < 5; i++) out[b + i] = Tf[i] - KELVIN;
  out[b + 5] = Te - KELVIN;
}
