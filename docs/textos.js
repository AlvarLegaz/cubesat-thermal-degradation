// Textos de la interfaz en español e inglés. Los textos fijos en español están en index.html (atributo
// data-t); aquí, sus traducciones y los mensajes que se generan al calcular. Mismo criterio de idioma que
// la web (idioma.py): ?lang=es|en, cookie «idioma», idioma del navegador y, si no, español.

const ES = {
  tituloPagina: 'Degradación térmica de satélites',
  leyendo: 'Leyendo el fichero…',
  leyendoPct: 'Leyendo el fichero… {p} %',
  preparando: 'Buscando eclipses y preparando las ventanas…',
  ajustando: 'Ajustando ventana {i} de {n} ({p} %) con {w} procesos',
  calculandoTendencia: 'Calculando tendencias…',
  listo: 'Listo: {n} ventanas en {s} s.',
  cancelado: 'Cálculo cancelado.',
  errorLeer: 'No se ha podido leer el fichero: {m}',
  errorEclipses: 'No se han encontrado eclipses. Puede que el fichero sea demasiado corto (hacen falta varias órbitas, unas 5 horas o más), que el umbral de «Opciones» no encaje con tus sensores solares o que esas columnas estén mal asignadas.',
  errorVentanas: 'No hay ventanas completas: hacen falta tramos continuos (huecos de 150 s como máximo) de al menos {o} órbitas y 200 muestras.',
  errorGeneral: 'Error en el cálculo: {m}',
  faltan: 'faltan columnas: {m}',
  ningunaColumna: '— sin asignar —',
  ficheroElegido: 'Fichero: {f} ({mb} MB).',
  descartadas: '{n} filas incompletas descartadas.',
  campoTimestamp: 'Tiempo (segundos Unix)',
  campoSol: 'Sensor solar {i}',
  campoT: 'Temperatura cara {i} (°C)',
  campoTint: 'Temperatura interior (°C)',
  modo_fijo: 'fijo', modo_altitud: 'altitud', modo_completo: 'completo',
  ejeCociente: 'Cociente (α−η)/ε',
  ejeAltitud: 'Altitud (km)',
  ejeBeta: '|β| (grados)',
  serieAltitud: 'altitud', serieBeta: '|β|',
  ariaCociente: 'Cociente por ventana frente a la fecha para los modos fijo, altitud y completo, con sus rectas de tendencia. Los valores están en la tabla de resumen.',
  ariaEntorno: 'Altitud deducida (km) y ángulo |β| (grados) de cada eclipse frente a la fecha.',
  porAnio: '%/año',
  minimaValor: '≈ {v} %/año',
  interpDecaimiento: 'Con el entorno fijo la tendencia es {f} %/año, frente a {c} %/año con el entorno completo: buena parte de la aparente degradación es el descenso de la órbita (más cerca de la Tierra, más calor) y la variación anual de la distancia al Sol, no un cambio de las superficies.',
  interpParecidas: 'Las tendencias con entorno fijo ({f} %/año) y completo ({c} %/año) son parecidas: el cambio de órbita apenas influye en este periodo.',
  interpDistintas: 'Las tendencias con entorno fijo ({f} %/año) y completo ({c} %/año) difieren: el modelo del entorno orbital cambia el resultado, y el completo es el más fiable.',
  interpSignificativa: 'La tendencia corregida ({c} %/año, IC95 {a} a {b}) excluye el cero: el cociente {dir} de forma significativa.',
  interpNoSignificativa: 'La tendencia corregida ({c} %/año, IC95 {a} a {b}) no excluye el cero: con estos datos no se detecta degradación mayor que la mínima detectable (≈ {m} %/año).',
  sube: 'sube (más absorción α o menos eficiencia η)',
  baja: 'baja',
  veredictoNo: 'No se detecta degradación: la tendencia corregida es compatible con cero.',
  veredictoSube: 'Se detecta un aumento del cociente: posible degradación.',
  veredictoBaja: 'El cociente baja de forma significativa: revisa los datos (no es lo esperable en una degradación).',
  falsaValor: '{f} → {c} %/año',
  cambiarIdioma: 'English',
};

const EN = {
  tituloPagina: 'Thermal degradation of satellites',
  saltar: 'Skip to content',
  principal: 'Main',
  navInvestigacion: 'Research',
  navGemelos: 'Digital twins',
  migaSatelite: 'CubeSat',
  pestanas: 'CubeSat simulator',
  pestMision: 'Mission (Spanish)', pestTermica: 'Thermal degradation',
  pestActitud: 'Attitude and wheels (Spanish)',
  titulo: 'Thermal degradation of satellites',
  intro: 'In orbit, ultraviolet radiation, atomic oxygen and contamination slowly darken the surfaces of a satellite: they absorb more sunlight and turn it into heat. This tool tracks that degradation <strong>using only the routine telemetry</strong> of a CubeSat: sun sensors and face temperatures.',
  aportes: '<li><strong>Degradation indicator.</strong> It fits a thermal model and computes, for every 3-orbit window, the ratio <strong>(α−η)/ε</strong> between the light that becomes heat and the ability to radiate it away, and its trend.</li><li><strong>Orbit without external data.</strong> It derives the altitude and the β angle from the eclipses.</li><li><strong>Corrects false degradation.</strong> Orbital decay and the Sun distance mimic degradation; the tool separates them.</li><li><strong>Tells you what you can detect.</strong> It computes the smallest degradation your data can reveal.</li>',
  pasos: '<li>Press <strong>Load demo</strong> to see a real example, or <strong>Use my data</strong> with a CSV in the format below.</li><li>With your own data, check which column is each sensor and press <strong>Analyse</strong>.</li><li>Read the verdict and download the results.</li>',
  datosTitulo: 'Data',
  botonDemo: 'Load demo (1KUNS-PF)',
  botonArchivo: 'Use my data (CSV)',
  atribucion: 'Data: 1KUNS-PF, A. Rodionov, Zenodo, <a href="https://doi.org/10.5281/zenodo.4394104" rel="noopener">doi:10.5281/zenodo.4394104</a>, CC BY 4.0. Open source: <a href="https://github.com/AlvarLegaz/cubesat-thermal-degradation" rel="noopener">GitHub</a>.',
  privacidad: 'All computation runs in your browser: your data is never sent to any server.',
  opcionesTitulo: 'Options',
  umbral: 'Eclipse threshold (sun sensor counts)',
  orbitas: 'Window length (orbits)',
  mapeoTitulo: 'Columns in your file',
  mapeoNota: 'Each field has been filled with the column of a similar name. Check it and press “Analyse”.',
  analizar: 'Analyse',
  cancelar: 'Cancel',
  resultadosTitulo: 'Results',
  minimaTexto: 'minimum detectable degradation (full model, 80% power)',
  ventanasTexto: 'windows fitted',
  eclipsesTexto: 'eclipses detected',
  graficaCociente: 'Ratio (α−η)/ε per window and trend, with the three environment models',
  graficaEntorno: 'Environment derived from eclipses: altitude and |β|',
  tablaTitulo: 'Summary per environment model',
  colModo: 'Environment', colVentanas: 'Windows', colRmse: 'Face RMSE (°C)', colCociente: 'Ratio (median)', colTendencia: 'Trend %/yr [95% CI]',
  modosNota: '<strong>fixed</strong>: constant Earth view factor (0.33), like a model without orbit. <strong>altitude</strong>: view factor from the derived altitude and irradiance from the Sun distance. <strong>full</strong>: also albedo from orbital phase and β angle.',
  descargar: 'Download results (CSV)',
  comoTitulo: 'How it works',
  comoPasos: '<li><strong>Eclipses.</strong> When no sun sensor exceeds the threshold, the satellite is in the Earth’s shadow. The time between eclipses gives the orbital period and, with Kepler’s third law, the <strong>altitude</strong>; the eclipse duration gives the angle <strong>|β|</strong> between the orbit and the Sun; the eclipse centre, the <strong>orbital phase</strong>.</li><li><strong>Environment loads.</strong> The altitude sets how much each face “sees” the Earth (terrestrial IR and albedo); phase and β set the albedo at each instant. The sun sensors give the Sun direction without assuming attitude.</li><li><strong>Thermal network.</strong> An 8-node model (6 faces, structure and electronics, plus thermistor lag) is fitted by least squares to the temperatures of each 3-orbit window.</li><li><strong>Trend.</strong> The ratio (α−η)/ε of each window is compared over time: slope of its logarithm (%/year) with a confidence interval from resampling whole months, because errors of nearby windows are correlated.</li><li><strong>Detection limit.</strong> The spread of the trend sets the smallest degradation the data can reveal with 80 % probability. A smaller trend cannot be told apart from zero.</li>',
  formatoTitulo: 'Data format',
  fmtColumna: 'Column', fmtQue: 'What it is', fmtUnidad: 'Unit',
  fmtFilas: '<tr><td><code>timestamp</code></td><td>Time of the sample</td><td>Unix seconds (UTC)</td></tr><tr><td><code>sol0</code> … <code>sol5</code></td><td>Sun sensor of each face. Pairs (0,2), (1,3) and (4,5) are opposite faces: +X/−X, +Y/−Y, +Z/−Z</td><td>counts or any unit proportional to light</td></tr><tr><td><code>T0</code> … <code>T4</code></td><td>Temperature of faces 0 to 4 (face 5 may be missing)</td><td>°C</td></tr><tr><td><code>Tint</code></td><td>Internal or on-board computer temperature</td><td>°C</td></tr>',
  formatoSupuesto: 'The satellite is assumed to be like a 1U CubeSat: a cube with one sun sensor and one temperature sensor per face. If no eclipses are found in your data, adjust the threshold under “Options”.',
  descargarEjemplo: '<a class="boton sec mini" href="ejemplo_formato.csv" download>Download a format example</a> <span class="nota">(30 rows: it shows the format but is too short to analyse)</span>',
  notaDemo: 'The demo uses the 1KUNS-PF telemetry reduced to one sample per minute so that it loads quickly; with all the data, the paper obtains +0.2 %/yr and a minimum detectable degradation of 2.8 %/yr.',
  falsaTexto: 'false degradation corrected (fixed → full)',
  formatoTexto: 'A CSV file (comma-separated) with one header row and one row per sample, in time order. Ideally one sample per minute or faster; gaps longer than 150 s split the series. At least 3 consecutive orbits (about 5 hours) are needed, and several months to see a trend. Column names may differ: when you load the file you can say which is which.',
  limitesTitulo: 'Limitations',
  limites: '<li>The method has been validated with a single satellite (1KUNS-PF).</li><li>A mean Earth albedo (0.30) with a Lambertian model is used: the absolute ratio depends on the albedo model (by about 16 %) and its trend can shift by about 1 %/year.</li><li>The ratio rises if absorptance α increases or cell efficiency η decreases: temperatures alone cannot tell them apart.</li><li>Gaps longer than 150 s split the series; windows with fewer than 200 samples are discarded.</li>',
  pie: 'Digital twins',
  leyendo: 'Reading the file…',
  leyendoPct: 'Reading the file… {p} %',
  preparando: 'Finding eclipses and preparing windows…',
  ajustando: 'Fitting window {i} of {n} ({p} %) with {w} workers',
  calculandoTendencia: 'Computing trends…',
  listo: 'Done: {n} windows in {s} s.',
  cancelado: 'Computation cancelled.',
  errorLeer: 'The file could not be read: {m}',
  errorEclipses: 'No eclipses found. The file may be too short (several orbits, about 5 hours or more, are needed), the threshold under “Options” may not suit your sun sensors, or those columns may be wrongly assigned.',
  errorVentanas: 'No complete windows: continuous segments (gaps of 150 s at most) of at least {o} orbits and 200 samples are needed.',
  errorGeneral: 'Computation error: {m}',
  faltan: 'missing columns: {m}',
  ningunaColumna: '— not assigned —',
  ficheroElegido: 'File: {f} ({mb} MB).',
  descartadas: '{n} incomplete rows discarded.',
  campoTimestamp: 'Time (Unix seconds)',
  campoSol: 'Sun sensor {i}',
  campoT: 'Face {i} temperature (°C)',
  campoTint: 'Internal temperature (°C)',
  modo_fijo: 'fixed', modo_altitud: 'altitude', modo_completo: 'full',
  ejeCociente: 'Ratio (α−η)/ε',
  ejeAltitud: 'Altitude (km)',
  ejeBeta: '|β| (degrees)',
  serieAltitud: 'altitude', serieBeta: '|β|',
  ariaCociente: 'Ratio per window versus date for the fixed, altitude and full models, with trend lines. Values are in the summary table.',
  ariaEntorno: 'Derived altitude (km) and |β| angle (degrees) of each eclipse versus date.',
  porAnio: '%/yr',
  minimaValor: '≈ {v} %/yr',
  interpDecaimiento: 'With the fixed environment the trend is {f} %/yr, versus {c} %/yr with the full environment: much of the apparent degradation is orbital decay (closer to the Earth, more heat) and the yearly change in the Sun distance, not a change in the surfaces.',
  interpParecidas: 'The trends with fixed ({f} %/yr) and full ({c} %/yr) environment are similar: the orbit change barely matters over this period.',
  interpDistintas: 'The trends with fixed ({f} %/yr) and full ({c} %/yr) environment differ: the orbital environment model changes the result, and the full one is the most reliable.',
  interpSignificativa: 'The corrected trend ({c} %/yr, 95% CI {a} to {b}) excludes zero: the ratio {dir} significantly.',
  interpNoSignificativa: 'The corrected trend ({c} %/yr, 95% CI {a} to {b}) does not exclude zero: these data show no degradation above the minimum detectable (≈ {m} %/yr).',
  sube: 'rises (more absorption α or less efficiency η)',
  baja: 'falls',
  veredictoNo: 'No degradation detected: the corrected trend is compatible with zero.',
  veredictoSube: 'The ratio increases significantly: possible degradation.',
  veredictoBaja: 'The ratio decreases significantly: check the data (this is not what degradation would do).',
  falsaValor: '{f} → {c} %/yr',
  cambiarIdioma: 'Español',
};

export const TEXTOS = { es: ES, en: EN };

function leerCookie(nombre) {
  const par = (globalThis.document?.cookie || '').split('; ').find((c) => c.startsWith(nombre + '='));
  return par ? decodeURIComponent(par.split('=')[1]) : null;
}

/** Idioma elegido como en idioma.py: ?lang, cookie «idioma», preferencias del navegador; por defecto español. */
export function elegirIdioma(entorno = globalThis) {
  const pedido = new URLSearchParams(entorno.location?.search || '').get('lang');
  if (pedido === 'es' || pedido === 'en') return pedido;
  const cookie = leerCookie('idioma');
  if (cookie === 'es' || cookie === 'en') return cookie;
  const preferidos = entorno.navigator?.languages || [entorno.navigator?.language || 'es'];
  const primero = preferidos.map((l) => String(l).slice(0, 2).toLowerCase()).find((l) => l === 'es' || l === 'en');
  return primero || 'es';
}

let actual = 'es';
export const fijarIdioma = (codigo) => { actual = codigo === 'en' ? 'en' : 'es'; };
export const idioma = () => actual;

/** Texto traducido con sustitución de {variables}. */
export function t(clave, vars = {}) {
  const base = TEXTOS[actual][clave] ?? ES[clave] ?? clave;
  return base.replace(/\{(\w+)\}/g, (_, k) => (k in vars ? vars[k] : `{${k}}`));
}

/** Número con la coma o el punto decimal del idioma. */
export function numero(v, decimales = 2) {
  if (!Number.isFinite(v)) return '—';
  return v.toLocaleString(actual === 'en' ? 'en-GB' : 'es-ES', { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
}
