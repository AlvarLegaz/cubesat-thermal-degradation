// Cadena completa sin interfaz: datos -> eclipses y entorno -> ventanas -> (ajustes) -> resumen.
// La página reparte los ajustes entre Web Workers; las pruebas de Node la ejecutan de un tirón.
import { crearEntorno, eventos, MODOS } from './entorno.js';
import { extraerVentana, prepararDatos, ventanas } from './datos.js';
import { ajustarVentana } from './ajuste.js';
import { minimaDetectable, resumir } from './tendencia.js';

/** Prepara el análisis: tramos, eclipses, entorno y ventanas. col: salida de parsearCsv. */
export function preparar(col, opciones = {}) {
  const datos = prepararDatos(col);
  const ev = eventos(datos, opciones.umbral ?? 122);
  if (ev.length < 2) throw new Error('sin-eclipses');
  const ent = crearEntorno(ev);
  const lista = ventanas(datos, opciones.orbitas ?? 3);
  return { datos, ev, ent, ventanas: lista };
}

/** Ajusta una ventana con los tres modos de entorno. */
export function ajustarTresModos(w, ent, opciones = {}) {
  return MODOS.map((modo) => ajustarVentana(w, ent, modo, opciones));
}

/** Ejecuta todo en el hilo actual (Node o pruebas). */
export function analizarTodo(col, opciones = {}) {
  const p = preparar(col, opciones);
  const filas = [];
  p.ventanas.forEach((v, i) => {
    filas.push(...ajustarTresModos(extraerVentana(p.datos, v), p.ent, opciones));
    if (opciones.alAvanzar) opciones.alAvanzar(i + 1, p.ventanas.length);
  });
  return { ...p, filas, ...concluir(filas) };
}

export function concluir(filas, opciones = {}) {
  const resumen = resumir(filas, opciones);
  return { resumen, minima: minimaDetectable(resumen) };
}
