// Lectura del CSV de telemetría, tramos continuos y ventanas de ajuste (como demo_referencia.py).

export const COLUMNAS = ['timestamp', 'sol0', 'sol1', 'sol2', 'sol3', 'sol4', 'sol5', 'T0', 'T1', 'T2', 'T3', 'T4', 'Tint'];
export const HUECO_MAX = 150;          // s: un hueco mayor corta el tramo
export const ORBITA_VENTANA = 91 * 60; // s
export const MIN_MUESTRAS = 200;

// Nombres alternativos con los que se rellenan solos los selectores del mapeo de columnas.
const ALIAS = {
  timestamp: ['timestamp', 'time', 'tiempo', 'unix', 't', 'fecha', 'date', 'epoch'],
  Tint: ['tint', 'obctemp0', 'obctemp', 'tobc', 't_int', 'tinterior', 'internal'],
};

export function separador(linea) {
  const candidatos = [',', ';', '\t'];
  return candidatos.reduce((a, b) => (linea.split(b).length > linea.split(a).length ? b : a));
}

export function cabecera(texto) {
  const linea = texto.split(/\r?\n/, 1)[0];
  const sep = separador(linea);
  return { sep, nombres: linea.split(sep).map((x) => x.trim().replace(/^"|"$/g, '')) };
}

const normal = (x) => x.toLowerCase().replace(/[^a-z0-9]/g, '');

/** Columna del fichero que corresponde a cada campo (por nombre exacto, alias o patrón sunSensorN / solarPanelTempN). */
export function mapeoAutomatico(nombres) {
  const n = nombres.map(normal);
  const mapeo = {};
  for (const campo of COLUMNAS) {
    const opciones = [normal(campo), ...(ALIAS[campo] || []), ...patrones(campo)];
    const i = opciones.map((o) => n.indexOf(o)).find((x) => x >= 0);
    mapeo[campo] = i === undefined ? null : nombres[i];
  }
  return mapeo;
}

function patrones(campo) {
  const m = campo.match(/^(sol|T)(\d)$/);
  if (!m) return [];
  return m[1] === 'sol' ? [`sunsensor${m[2]}`, `sun${m[2]}`, `css${m[2]}`] : [`solarpaneltemp${m[2]}`, `tcara${m[2]}`, `tface${m[2]}`, `temp${m[2]}`];
}

function aNumero(x) {
  const v = Number(x);
  if (x !== '' && Number.isFinite(v)) return v;
  const f = Date.parse(x);
  return Number.isFinite(f) ? f / 1000 : NaN;
}

/** Convierte el texto CSV en columnas numéricas según el mapeo; descarta filas incompletas y ordena por tiempo. */
export function parsearCsv(texto, mapeo, alAvanzar) {
  const lineas = texto.split(/\r?\n/);
  const { sep, nombres } = cabecera(lineas[0]);
  const idx = COLUMNAS.map((c) => nombres.indexOf(mapeo[c]));
  const faltan = COLUMNAS.filter((c, j) => idx[j] < 0);
  if (faltan.length) throw new Error('faltan columnas: ' + faltan.join(', '));
  const col = COLUMNAS.map(() => []);
  let descartadas = 0;
  for (let i = 1; i < lineas.length; i++) {
    if (!lineas[i]) continue;
    if (!leerFila(lineas[i].split(sep), idx, col)) descartadas++;
    if (alAvanzar && i % 20000 === 0) alAvanzar(i / lineas.length);
  }
  return { ...ordenar(col), descartadas };
}

function leerFila(campos, idx, col) {
  const vals = idx.map((j) => aNumero((campos[j] || '').trim().replace(/^"|"$/g, '')));
  if (vals.some((v) => Number.isNaN(v))) return false;
  vals.forEach((v, j) => col[j].push(v));
  return true;
}

function ordenar(col) {
  const orden = col[0].map((_, i) => i).sort((a, b) => col[0][a] - col[0][b]);
  const c = col.map((v) => Float64Array.from(orden, (i) => v[i]));
  return { t: c[0], sol: c.slice(1, 7), T: c.slice(7, 12), Tint: c[12] };
}

/** Tramos continuos: [{ini, fin}) separados por huecos > HUECO_MAX. */
export function tramos(t) {
  const lista = [];
  let ini = 0;
  for (let k = 1; k <= t.length; k++) {
    if (k === t.length || t[k] - t[k - 1] > HUECO_MAX) {
      lista.push({ ini, fin: k });
      ini = k;
    }
  }
  return lista;
}

function primerIndice(t, ini, fin, x) {
  let lo = ini, hi = fin;
  while (lo < hi) {
    const m = (lo + hi) >> 1;
    if (t[m] < x) lo = m + 1; else hi = m;
  }
  return lo;
}

/** Ventanas sin solape de nOrbitas x 91 min dentro de cada tramo (>= 200 muestras). */
export function ventanas(datos, nOrbitas = 3) {
  const L = nOrbitas * ORBITA_VENTANA;
  const lista = [];
  datos.tramos.forEach((tr, j) => {
    const t0 = datos.t[tr.ini], tN = datos.t[tr.fin - 1];
    for (let k = 0; tN - (t0 + k * L) >= L - 120; k++) {
      const a = primerIndice(datos.t, tr.ini, tr.fin, t0 + k * L);
      const b = primerIndice(datos.t, tr.ini, tr.fin, t0 + (k + 1) * L);
      if (b - a >= MIN_MUESTRAS) lista.push({ tramo: j, ini: a, fin: b });
    }
  });
  return lista;
}

/** Copia los datos de una ventana para enviarla a un worker. */
export function extraerVentana(datos, v) {
  const corta = (c) => c.slice(v.ini, v.fin);
  return { tramo: v.tramo, t: corta(datos.t), sol: datos.sol.map(corta), T: datos.T.map(corta), Tint: corta(datos.Tint) };
}

/** Datos listos para analizar: columnas + tramos. */
export function prepararDatos(col) {
  return { ...col, tramos: tramos(col.t) };
}
