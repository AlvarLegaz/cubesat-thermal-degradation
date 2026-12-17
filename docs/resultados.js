// Presentación de resultados: tabla resumen, gráficas, interpretación automática y descarga en CSV.
import { COLORES, dibujar } from './grafica.js';
import { ANIO } from './tendencia.js';
import { MODOS } from './entorno.js';
import { idioma, numero, t } from './textos.js';
import { NOMBRES } from './ajuste.js';

const FORMAS = { fijo: 'cuadrado', altitud: 'triangulo', completo: 'circulo' };
const $ = (id) => document.getElementById(id);

export const conSigno = (v, d = 1) => (v > 0 ? '+' : '') + numero(v, d);

function filaTabla(r) {
  const tr = document.createElement('tr');
  const celdas = [t('modo_' + r.modo), String(r.ventanas), numero(r.rmse, 2), numero(r.cociente, 3),
    `${conSigno(r.tendencia, 2)} [${conSigno(r.ic[0], 2)}, ${conSigno(r.ic[1], 2)}]`];
  celdas.forEach((texto, i) => {
    const td = document.createElement(i === 0 ? 'th' : 'td');
    if (i === 0) td.scope = 'row'; else td.className = 'num';
    td.textContent = texto;
    tr.append(td);
  });
  return tr;
}

function pintarTabla(resumen) {
  $('tabla-resumen').replaceChildren(...resumen.map(filaTabla));
}

/** Frase automática: ¿el decaimiento orbital imita degradación? ¿la tendencia corregida excluye el cero? */
export function interpretar(resumen, minima) {
  const fijo = resumen.find((r) => r.modo === 'fijo');
  const comp = resumen.find((r) => r.modo === 'completo');
  const f = conSigno(fijo.tendencia), c = conSigno(comp.tendencia);
  const dif = fijo.tendencia - comp.tendencia;
  const umbral = Math.max(1, 0.5 * Math.abs(comp.tendencia));
  const clave = dif > umbral ? 'interpDecaimiento' : Math.abs(dif) <= umbral ? 'interpParecidas' : 'interpDistintas';
  const primera = t(clave, { f, c });
  const [a, b] = comp.ic;
  const signif = a > 0 || b < 0;
  const segunda = t(signif ? 'interpSignificativa' : 'interpNoSignificativa',
    { c, a: conSigno(a), b: conSigno(b), m: numero(minima, 1), dir: t(comp.tendencia > 0 ? 'sube' : 'baja') });
  return primera + ' ' + segunda;
}

function seriesCociente(filas, resumen) {
  return MODOS.map((modo) => {
    const g = filas.filter((f) => f.modelo === modo);
    const r = resumen.find((x) => x.modo === modo).recta;
    return {
      nombre: t('modo_' + modo), color: COLORES[modo], forma: FORMAS[modo], x: g.map((f) => f.t0), y: g.map((f) => f.cociente),
      recta: (x) => Math.exp(r.ordenada + r.pendiente * (x - r.tMin) / ANIO),
    };
  });
}

function seriesEntorno(ev) {
  const x = ev.map((e) => e.tc);
  return [
    { nombre: t('serieAltitud'), color: COLORES.altitudKm, forma: 'circulo', x, y: ev.map((e) => e.h), eje: 'izq', radio: 2 },
    { nombre: t('serieBeta'), color: COLORES.beta, forma: 'cuadrado', x, y: ev.map((e) => Math.abs(e.beta) * 180 / Math.PI), eje: 'der', radio: 1.8 },
  ];
}

let ultimo = null;

export function redibujar() {
  if (!ultimo) return;
  const { filas, resumen, ev } = ultimo;
  dibujar($('grafica-cociente'), { series: seriesCociente(filas, resumen), ejeIzq: t('ejeCociente'), recortar: true }, idioma());
  dibujar($('grafica-entorno'), { series: seriesEntorno(ev), ejeIzq: t('ejeAltitud'), ejeDer: t('ejeBeta') }, idioma());
}

export function mostrarResultados(res) {
  ultimo = res;
  $('resultados').hidden = false;
  pintarTabla(res.resumen);
  $('minima').textContent = t('minimaValor', { v: numero(res.minima, 1) });
  $('n-ventanas').textContent = String(res.filas.length / MODOS.length);
  $('n-eclipses').textContent = String(res.ev.length);
  $('interpretacion').textContent = interpretar(res.resumen, res.minima);
  const fijo = res.resumen.find((r) => r.modo === 'fijo'), comp = res.resumen.find((r) => r.modo === 'completo');
  $('falsa').textContent = t('falsaValor', { f: conSigno(fijo.tendencia), c: conSigno(comp.tendencia) });
  const [a, b] = comp.ic;
  const ver = a > 0 ? 'veredictoSube' : b < 0 ? 'veredictoBaja' : 'veredictoNo';
  $('veredicto').textContent = t(ver);
  $('veredicto').className = 'veredicto ' + (ver === 'veredictoNo' ? 'neutro' : 'alerta');
  $('nota-demo').hidden = !res.esDemo;
  $('grafica-cociente').setAttribute('aria-label', t('ariaCociente'));
  $('grafica-entorno').setAttribute('aria-label', t('ariaEntorno'));
  redibujar();
}

/** CSV con una fila por ventana y modo. */
export function csvResultados(filas) {
  const cols = ['t0', 'fecha_utc', 'tramo', 'modelo', 'n', 'cociente', 'rmse_caras', ...NOMBRES, 'tau_s'];
  const lineas = filas.slice().sort((a, b) => a.t0 - b.t0 || MODOS.indexOf(a.modelo) - MODOS.indexOf(b.modelo))
    .map((f) => cols.map((c) => (c === 'fecha_utc' ? new Date(f.t0 * 1000).toISOString() : f[c])).join(','));
  return [cols.join(','), ...lineas].join('\n') + '\n';
}

export function descargar() {
  if (!ultimo) return;
  const blob = new Blob([csvResultados(ultimo.filas)], { type: 'text/csv' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'degradacion_termica_resultados.csv';
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
