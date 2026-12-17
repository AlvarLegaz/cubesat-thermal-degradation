// Página: idioma, carga de datos (demostración o CSV propio con mapeo de columnas), progreso y resultados.
import { COLUMNAS, cabecera, extraerVentana, mapeoAutomatico } from './datos.js';
import { concluir, preparar } from './analisis.js';
import { ajustarEnParalelo, Cancelado, leerEnTrabajador } from './reparto.js';
import { descargar, mostrarResultados, redibujar } from './resultados.js';
import { iniciarModelo3D } from './modelo3d.js';
import { elegirIdioma, fijarIdioma, idioma, numero, t, TEXTOS } from './textos.js';

const $ = (id) => document.getElementById(id);
const URL_DEMO = new URL('demo_1kunspf.csv', import.meta.url).href;
let tareaActual = null;
let archivoElegido = null;

/* ---------- idioma ---------- */

function traducirPagina() {
  const en = idioma() === 'en';
  document.documentElement.lang = idioma();
  document.title = t('tituloPagina');
  if (en) {
    document.querySelectorAll('[data-t]').forEach((el) => { if (TEXTOS.en[el.dataset.t]) el.innerHTML = TEXTOS.en[el.dataset.t]; });
    document.querySelectorAll('[data-t-aria]').forEach((el) => el.setAttribute('aria-label', t(el.dataset.tAria)));
  }
  const enlace = $('cambio-idioma');
  const otro = en ? 'es' : 'en';
  enlace.href = '?lang=' + otro;
  enlace.hreflang = otro;
  enlace.lang = otro;
  enlace.textContent = t('cambiarIdioma');
}

/* ---------- estado y progreso ---------- */

function mostrarProgreso(texto, fraccion) {
  $('progreso').hidden = false;
  $('estado').textContent = texto;
  if (fraccion !== undefined) $('barra-progreso').style.width = (100 * fraccion).toFixed(1) + '%';
}

function mostrarError(texto) {
  $('error').textContent = texto;
  $('error').hidden = false;
}

function ocupado(si) {
  $('boton-demo').disabled = si;
  $('archivo').disabled = si;
  $('cancelar').hidden = !si;
  document.querySelectorAll('#mapeo button, #mapeo select').forEach((el) => { el.disabled = si; });
}

function opciones() {
  const umbral = Number($('umbral').value);
  const orbitas = Math.round(Number($('orbitas').value));
  return { umbral: umbral > 0 ? umbral : 122, orbitas: orbitas >= 1 ? orbitas : 3 };
}

// Deja pintar el progreso antes de un cálculo largo. requestAnimationFrame no llega si la pestaña está oculta,
// así que un temporizador lo sustituye para que el cálculo no se quede parado.
const siguienteFotograma = () => new Promise((r) => {
  let hecho = false;
  const seguir = () => { if (!hecho) { hecho = true; setTimeout(r, 0); } };
  requestAnimationFrame(seguir);
  setTimeout(seguir, 100);
});

/* ---------- cálculo ---------- */

async function leer(peticion) {
  mostrarProgreso(t('leyendo'), 0);
  tareaActual = leerEnTrabajador(peticion, (f) => mostrarProgreso(t('leyendoPct', { p: Math.round(100 * f) }), 0.1 * f));
  return tareaActual.promesa;
}

async function ajustar(p, op) {
  const ws = p.ventanas.map((v) => extraerVentana(p.datos, v));
  const inicio = performance.now();
  tareaActual = ajustarEnParalelo(ws, p.ent, op, (i, n) =>
    mostrarProgreso(t('ajustando', { i, n, p: Math.round(100 * i / n), w: tareaActual.procesos }), 0.1 + 0.9 * i / n));
  mostrarProgreso(t('ajustando', { i: 0, n: ws.length, p: 0, w: tareaActual.procesos }), 0.1);
  const filas = await tareaActual.promesa;
  return { filas, segundos: (performance.now() - inicio) / 1000 };
}

function prepararConAvisos(col, op) {
  try {
    const p = preparar(col, op);
    if (!p.ventanas.length) throw new Error(t('errorVentanas', { o: op.orbitas }));
    return p;
  } catch (err) {
    throw err.message === 'sin-eclipses' ? new Error(t('errorEclipses')) : err;
  }
}

async function ejecutar(peticion) {
  const op = opciones();
  $('error').hidden = true;
  ocupado(true);
  try {
    const col = await leer(peticion);
    mostrarProgreso(t('preparando'), 0.1);
    await siguienteFotograma();
    const p = prepararConAvisos(col, op);
    const { filas, segundos } = await ajustar(p, op);
    mostrarProgreso(t('calculandoTendencia'), 1);
    await siguienteFotograma();
    mostrarResultados({ ...p, filas, ...concluir(filas), esDemo: Boolean(peticion.url) });
    const extra = col.descartadas ? ' ' + t('descartadas', { n: col.descartadas }) : '';
    mostrarProgreso(t('listo', { n: p.ventanas.length, s: numero(segundos, 1) }) + extra, 1);
    $('resultados').scrollIntoView({ behavior: 'smooth', block: 'start' });
  } catch (err) {
    if (err instanceof Cancelado) mostrarProgreso(t('cancelado'), 0);
    else mostrarError(t('errorGeneral', { m: err.message }));
  } finally {
    tareaActual = null;
    ocupado(false);
  }
}

/* ---------- mapeo de columnas ---------- */

function etiquetaCampo(campo) {
  if (campo === 'timestamp') return t('campoTimestamp');
  if (campo === 'Tint') return t('campoTint');
  const i = campo.slice(-1);
  return campo.startsWith('sol') ? t('campoSol', { i }) : t('campoT', { i });
}

function selectorCampo(campo, nombres, elegido) {
  const label = document.createElement('label');
  const span = document.createElement('span');
  span.textContent = `${etiquetaCampo(campo)} · ${campo}`;
  const sel = document.createElement('select');
  sel.name = campo;
  sel.append(new Option(t('ningunaColumna'), ''), ...nombres.map((n) => new Option(n, n, false, n === elegido)));
  label.append(span, sel);
  return label;
}

async function elegirArchivo(archivo) {
  if (!archivo) return;
  archivoElegido = archivo;
  const { nombres } = cabecera(await archivo.slice(0, 65536).text());
  const auto = mapeoAutomatico(nombres);
  $('mapeo-campos').replaceChildren(...COLUMNAS.map((c) => selectorCampo(c, nombres, auto[c])));
  $('mapeo-fichero').textContent = t('ficheroElegido', { f: archivo.name, mb: numero(archivo.size / 1e6, 1) });
  $('mapeo').hidden = false;
  $('mapeo').querySelector('select')?.focus();
}

function enviarMapeo(ev) {
  ev.preventDefault();
  const mapeo = Object.fromEntries(COLUMNAS.map((c) => [c, ev.target.elements[c].value || null]));
  const faltan = COLUMNAS.filter((c) => !mapeo[c]);
  if (faltan.length) return mostrarError(t('faltan', { m: faltan.join(', ') }));
  ejecutar({ archivo: archivoElegido, mapeo });
}

/* ---------- arranque ---------- */

function iniciar() {
  fijarIdioma(elegirIdioma());
  traducirPagina();
  $('cancelar').hidden = true;
  $('boton-demo').addEventListener('click', () => {
    $('mapeo').hidden = true;
    ejecutar({ url: URL_DEMO, mapeo: mapeoAutomatico(COLUMNAS) });
  });
  $('archivo').addEventListener('change', (ev) => elegirArchivo(ev.target.files[0]).catch((e) => mostrarError(t('errorLeer', { m: e.message }))));
  $('mapeo').addEventListener('submit', enviarMapeo);
  $('cancelar').addEventListener('click', () => tareaActual?.cancelar());
  $('descargar').addEventListener('click', descargar);
  iniciarModelo3D($('satelite3d'));
  let espera;
  new ResizeObserver(() => { clearTimeout(espera); espera = setTimeout(redibujar, 120); }).observe($('resultados'));
}

iniciar();
