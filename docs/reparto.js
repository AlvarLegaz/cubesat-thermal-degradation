// Reparto del trabajo entre Web Workers: lectura del CSV en segundo plano y ajustes en paralelo.

const URL_TRABAJADOR = new URL('trabajador.js', import.meta.url);

export class Cancelado extends Error {}

export function numeroProcesos() {
  return Math.max(1, (navigator.hardwareConcurrency || 2) - 1);
}

function nuevoTrabajador() {
  return new Worker(URL_TRABAJADOR, { type: 'module' });
}

/** Lee el CSV (url o File) en un worker. Devuelve { promesa, cancelar }. */
export function leerEnTrabajador(peticion, alAvanzar) {
  const w = nuevoTrabajador();
  let rechazar;
  const promesa = new Promise((resolver, rech) => {
    rechazar = rech;
    w.onmessage = ({ data }) => {
      if (data.tipo === 'avanceLectura') alAvanzar(data.f);
      else { w.terminate(); data.tipo === 'datos' ? resolver(data.col) : rech(new Error(data.mensaje)); }
    };
    w.onerror = (e) => { w.terminate(); rech(new Error(e.message || 'worker')); };
    w.postMessage({ tipo: 'leer', ...peticion });
  });
  return { promesa, cancelar: () => { w.terminate(); rechazar(new Cancelado()); } };
}

/** Ajusta las ventanas en paralelo. alAvanzar(hechas, total). Devuelve { promesa, cancelar }. */
export function ajustarEnParalelo(ventanas, entorno, opciones, alAvanzar) {
  const n = Math.min(numeroProcesos(), ventanas.length);
  const trabajadores = Array.from({ length: n }, nuevoTrabajador);
  const terminar = () => trabajadores.forEach((w) => w.terminate());
  let rechazar;
  const promesa = new Promise((resolver, rech) => {
    rechazar = (e) => { terminar(); rech(e); };
    const estado = { siguiente: 0, hechas: 0, filas: [] };
    const enviar = (w) => {
      if (estado.siguiente >= ventanas.length) return;
      const id = estado.siguiente++;
      w.postMessage({ tipo: 'ajustar', id, ventana: ventanas[id] });
    };
    for (const w of trabajadores) {
      w.onmessage = ({ data }) => {
        if (data.tipo === 'error') return rechazar(new Error(data.mensaje));
        estado.filas.push(...data.filas);
        alAvanzar(++estado.hechas, ventanas.length);
        if (estado.hechas === ventanas.length) { terminar(); resolver(estado.filas); } else enviar(w);
      };
      w.onerror = (e) => rechazar(new Error(e.message || 'worker'));
      w.postMessage({ tipo: 'entorno', entorno, opciones });
      enviar(w);
    }
  });
  return { promesa, cancelar: () => rechazar(new Cancelado()), procesos: n };
}
