// Web Worker (módulo): lee y convierte el CSV, o ajusta ventanas con los tres modos de entorno.
import { parsearCsv } from './datos.js';
import { ajustarTresModos } from './analisis.js';

let entorno = null;
let opciones = {};

async function leer({ url, archivo, mapeo }) {
  const texto = url ? await (await fetch(url)).text() : await archivo.text();
  const col = parsearCsv(texto, mapeo, (f) => postMessage({ tipo: 'avanceLectura', f }));
  const buffers = [col.t, col.Tint, ...col.sol, ...col.T].map((a) => a.buffer);
  postMessage({ tipo: 'datos', col }, buffers);
}

function ajustar({ id, ventana }) {
  postMessage({ tipo: 'filas', id, filas: ajustarTresModos(ventana, entorno, opciones) });
}

const ACCIONES = {
  leer,
  entorno: (m) => { entorno = m.entorno; opciones = m.opciones || {}; },
  ajustar,
};

self.onmessage = async (ev) => {
  try {
    await ACCIONES[ev.data.tipo](ev.data);
  } catch (err) {
    postMessage({ tipo: 'error', id: ev.data.id, mensaje: String(err?.message || err) });
  }
};
