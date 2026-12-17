// Modelo 3D de 1KUNS-PF (CubeSat 1U) dibujado en <canvas> 2D, sin bibliotecas externas.
// Cada pieza es una caja o un cilindro con su ficha; clic derecho (o pulsación larga) muestra la ficha.
// Datos publicados: 1U, 1 kg, células de silicio propias, dos microcámaras COTS, tarjeta de telemetría propia,
// control de actitud de 3 ejes con rueda de inercia, estabilización magnética pasiva, baliza recibida por SatNOGS,
// un sensor solar y un termistor por cara (el de −Z averiado), lanzado desde el módulo Kibo (J-SSOD).
// El resto (tamaños, materiales, masas, disposición interna) son valores típicos de un CubeSat 1U.
import { idioma } from './textos.js';

const UI = {
  es: {
    titulo: 'El satélite: 1KUNS-PF',
    nota: 'Arrastra para girar y usa la rueda o los botones para acercar. Haz clic derecho sobre una pieza (en el móvil, mantenla pulsada) para ver su ficha.',
    explosion: 'Vista explosionada', paneles: 'Ocultar paneles solares', reiniciar: 'Restablecer vista',
    todo: 'Mostrar todo', ocultar: 'Ocultar pieza', aislar: 'Ver solo esta', cerrar: 'Cerrar',
    acercar: 'Acercar', alejar: 'Alejar', lista: 'Lista de piezas',
    funcion: 'Función', material: 'Material', dims: 'Dimensiones', masa: 'Masa', nodo: 'Nodo del modelo térmico',
    telem: 'Telemetría', fuente: 'Origen del dato',
    pub: 'Publicado', sup: 'Supuesto: valor típico de un CubeSat 1U', mix: 'Mixto: la pieza está documentada; tamaño y detalles, supuestos',
    masaTotal: 'Masa sumada del modelo: {m} g (publicada: 1 kg; faltan cables, tornillería y conectores).',
    leyenda: 'Las fichas indican qué está documentado y qué es un valor típico de un CubeSat 1U: no hay planos públicos de 1KUNS-PF.',
    aria: 'Modelo 3D del CubeSat 1KUNS-PF',
  },
  en: {
    titulo: 'The satellite: 1KUNS-PF',
    nota: 'Drag to rotate; use the wheel or the buttons to zoom. Right-click a part (on a phone, press and hold it) to see its data sheet.',
    explosion: 'Exploded view', paneles: 'Hide solar panels', reiniciar: 'Reset view',
    todo: 'Show all', ocultar: 'Hide part', aislar: 'Show only this', cerrar: 'Close',
    acercar: 'Zoom in', alejar: 'Zoom out', lista: 'Parts list',
    funcion: 'Function', material: 'Material', dims: 'Dimensions', masa: 'Mass', nodo: 'Thermal model node',
    telem: 'Telemetry', fuente: 'Data source',
    pub: 'Published', sup: 'Assumed: typical 1U CubeSat value', mix: 'Mixed: the part is documented; size and details assumed',
    masaTotal: 'Summed model mass: {m} g (published: 1 kg; cables, fasteners and connectors are not modelled).',
    leyenda: 'Data sheets state what is documented and what is a typical 1U CubeSat value: no public drawings of 1KUNS-PF exist.',
    aria: '3D model of the 1KUNS-PF CubeSat',
  },
};
const u = (k) => UI[idioma()][k] ?? UI.es[k];

/* ---------- fichas ---------- */

const CARAS = [
  { id: '+X', n: [1, 0, 0], sol: 0, T: 0 }, { id: '+Y', n: [0, 1, 0], sol: 1, T: 1 },
  { id: '−X', n: [-1, 0, 0], sol: 2, T: 2 }, { id: '−Y', n: [0, -1, 0], sol: 3, T: 3 },
  { id: '+Z', n: [0, 0, 1], sol: 4, T: 4 }, { id: '−Z', n: [0, 0, -1], sol: 5, T: null },
];
const NODO_CARA = (c) => ({
  es: `Cara ${c}: α−η = 0,65 (α = 0,78, η = 0,13), ε = 0,82, A = 0,01 m², C = 45 J/K, G = 0,05 W/K. κ ajustado (mediana, entorno completo): 0,91`,
  en: `Face ${c}: α−η = 0.65 (α = 0.78, η = 0.13), ε = 0.82, A = 0.01 m², C = 45 J/K, G = 0.05 W/K. Fitted κ (median, full environment): 0.91`,
});
const NODO_EST = { es: 'Estructura: C = 150 J/K (sin sensor de temperatura)', en: 'Structure: C = 150 J/K (no temperature sensor)' };
const NODO_ELEC = { es: 'Electrónica: C = 450 J/K, Q = 0,8 W, Gₑ = 0,10 W/K', en: 'Electronics: C = 450 J/K, Q = 0.8 W, Gₑ = 0.10 W/K' };
const NINGUNA = { es: '—', en: '—' };

// nombre, función y material en los dos idiomas; dims y masa (g por unidad); nodo; telemetría; fuente
function ficha(o) { return o; }
const F = {
  rail: ficha({ nombre: { es: 'Raíl de la estructura', en: 'Structure rail' },
    funcion: { es: 'Una de las cuatro aristas del cubo; desliza por las guías del lanzador J-SSOD del módulo Kibo.', en: 'One of the four cube edges; slides along the guides of the J-SSOD deployer on the Kibo module.' },
    material: { es: 'Aluminio 7075 anodizado duro', en: 'Hard-anodised aluminium 7075' },
    dims: '8,5 × 8,5 × 113,5 mm', masa: 22, nodo: NODO_EST, telem: NINGUNA, fuente: 'mix' }),
  marco: ficha({ nombre: { es: 'Travesaño del marco', en: 'Frame cross-bar' },
    funcion: { es: 'Une los raíles arriba y abajo y sostiene los paneles.', en: 'Joins the rails at top and bottom and holds the panels.' },
    material: { es: 'Aluminio 6061 anodizado', en: 'Anodised aluminium 6061' },
    dims: '83 × 6 × 6 mm', masa: 6, nodo: NODO_EST, telem: NINGUNA, fuente: 'sup' }),
  varilla: ficha({ nombre: { es: 'Varilla roscada de la pila', en: 'Stack threaded rod' },
    funcion: { es: 'Atraviesa y fija las tarjetas electrónicas (formato PC/104) a la estructura.', en: 'Runs through and fixes the electronic boards (PC/104 format) to the structure.' },
    material: { es: 'Acero inoxidable M3 con separadores', en: 'M3 stainless steel with spacers' },
    dims: 'Ø3 × 82 mm', masa: 5, nodo: NODO_EST, telem: NINGUNA, fuente: 'sup' }),
  interruptor: ficha({ nombre: { es: 'Interruptor de despliegue', en: 'Deployment switch' },
    funcion: { es: 'Mantiene el satélite apagado mientras está comprimido dentro del lanzador; lo enciende al salir.', en: 'Keeps the satellite off while compressed inside the deployer; switches it on at release.' },
    material: { es: 'Microinterruptor con émbolo de acero', en: 'Micro-switch with steel plunger' },
    dims: 'Ø3 × 2 mm (émbolo)', masa: 2, nodo: NODO_EST, telem: NINGUNA, fuente: 'sup' }),
  muelle: ficha({ nombre: { es: 'Muelle de separación', en: 'Separation spring' },
    funcion: { es: 'Empuja el satélite para separarlo de otros en el lanzador.', en: 'Pushes the satellite apart from others in the deployer.' },
    material: { es: 'Acero inoxidable', en: 'Stainless steel' }, dims: 'Ø3 × 2 mm', masa: 1, nodo: NODO_EST, telem: NINGUNA, fuente: 'sup' }),
  bateriaTarjeta: ficha({ nombre: { es: 'Tarjeta de baterías', en: 'Battery board' },
    funcion: { es: 'Sostiene las baterías, con protección y calefactor.', en: 'Holds the batteries, with protection and heater.' },
    material: { es: 'FR-4, 1,6 mm', en: 'FR-4, 1.6 mm' }, dims: '82 × 82 × 1,6 mm', masa: 20, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'sup' }),
  bateria: ficha({ nombre: { es: 'Batería de ion-litio', en: 'Lithium-ion battery' },
    funcion: { es: 'Almacena la energía de los paneles para los eclipses (unos 35 min de cada órbita de 92 min).', en: 'Stores solar energy for the eclipses (about 35 min of each 92-min orbit).' },
    material: { es: 'Celda 18650, 3,7 V, unos 2,6 Ah', en: '18650 cell, 3.7 V, about 2.6 Ah' },
    dims: 'Ø18,4 × 65 mm', masa: 46, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'mix' }),
  eps: ficha({ nombre: { es: 'Sistema de energía (EPS)', en: 'Power system (EPS)' },
    funcion: { es: 'Recoge la potencia de los paneles (seguimiento del punto de máxima potencia), carga las baterías y da 3,3 y 5 V.', en: 'Collects panel power (maximum power point tracking), charges the batteries and supplies 3.3 and 5 V.' },
    material: { es: 'FR-4 con componentes', en: 'FR-4 with components' }, dims: '82 × 82 × 1,6 mm', masa: 40, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'mix' }),
  obc: ficha({ nombre: { es: 'Ordenador de a bordo (OBC)', en: 'On-board computer (OBC)' },
    funcion: { es: 'Gobierna el satélite y guarda la telemetría. Su sensor de temperatura se usa como temperatura de la electrónica.', en: 'Runs the satellite and stores telemetry. Its temperature sensor is used as the electronics temperature.' },
    material: { es: 'FR-4, microcontrolador', en: 'FR-4, microcontroller' }, dims: '82 × 82 × 1,6 mm', masa: 35, nodo: NODO_ELEC,
    telem: { es: 'obcTemp0 (temperatura interior, Tint)', en: 'obcTemp0 (internal temperature, Tint)' }, fuente: 'mix' }),
  tlm: ficha({ nombre: { es: 'Tarjeta de telemetría (diseño propio)', en: 'Telemetry board (in-house design)' },
    funcion: { es: 'Tarjeta diseñada por la Universidad de Nairobi que gestiona los equipos experimentales; es uno de los objetivos de prueba de la misión.', en: 'Board designed at the University of Nairobi that manages the experimental devices; one of the mission\'s test objectives.' },
    material: { es: 'FR-4', en: 'FR-4' }, dims: '82 × 82 × 1,6 mm', masa: 35, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'mix' }),
  radio: ficha({ nombre: { es: 'Transceptor UHF', en: 'UHF transceiver' },
    funcion: { es: 'Envía la baliza de telemetría (aproximadamente una por minuto) que reciben las estaciones de la red SatNOGS, de donde salen los datos de esta herramienta.', en: 'Sends the telemetry beacon (about one per minute) received by the SatNOGS network, the source of this tool\'s data.' },
    material: { es: 'FR-4 con blindaje de aluminio', en: 'FR-4 with aluminium shield' }, dims: '82 × 82 × 1,6 mm', masa: 45, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'mix' }),
  adcs: ficha({ nombre: { es: 'Control de actitud de 3 ejes (experimental)', en: '3-axis attitude control (experimental)' },
    funcion: { es: 'Sistema propio de control de actitud de tres ejes con rueda de inercia, en prueba durante la misión.', en: 'In-house three-axis attitude control system with a momentum wheel, tested during the mission.' },
    material: { es: 'FR-4', en: 'FR-4' }, dims: '82 × 82 × 1,6 mm', masa: 40, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'mix' }),
  rueda: ficha({ nombre: { es: 'Rueda de inercia', en: 'Momentum wheel' },
    funcion: { es: 'Al acelerarla o frenarla, el satélite gira en sentido contrario.', en: 'Speeding it up or slowing it down turns the satellite the opposite way.' },
    material: { es: 'Volante de latón con motor sin escobillas', en: 'Brass flywheel with brushless motor' }, dims: 'Ø25 × 10 mm', masa: 30, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'mix' }),
  iman: ficha({ nombre: { es: 'Imán permanente', en: 'Permanent magnet' },
    funcion: { es: 'Tras frenar el giro inicial, alinea el satélite con el campo magnético terrestre (estabilización magnética pasiva). Por eso la iluminación de cada cara cambia a lo largo de la órbita.', en: 'After the initial detumbling, aligns the satellite with the Earth\'s magnetic field (passive magnetic stabilisation). This is why the illumination of each face changes along the orbit.' },
    material: { es: 'NdFeB', en: 'NdFeB' }, dims: 'Ø4 × 14 mm', masa: 2, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'mix' }),
  histeresis: ficha({ nombre: { es: 'Varilla de histéresis', en: 'Hysteresis rod' },
    funcion: { es: 'Disipa la energía de giro y amortigua las oscilaciones alrededor del campo magnético.', en: 'Dissipates spin energy and damps oscillations around the magnetic field.' },
    material: { es: 'Aleación de alta permeabilidad (permalloy)', en: 'High-permeability alloy (permalloy)' }, dims: '1,5 × 1,5 × 60 mm', masa: 1, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'sup' }),
  antenaTarjeta: ficha({ nombre: { es: 'Módulo de despliegue de antenas', en: 'Antenna deployment module' },
    funcion: { es: 'Retiene las antenas plegadas con un hilo de nailon que se quema con una resistencia tras la separación.', en: 'Holds the folded antennas with a nylon wire burnt by a resistor after separation.' },
    material: { es: 'FR-4', en: 'FR-4' }, dims: '82 × 82 × 1,6 mm', masa: 25, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'sup' }),
  antena: ficha({ nombre: { es: 'Antena de cinta (UHF)', en: 'Tape antenna (UHF)' },
    funcion: { es: 'Mitad del dipolo de la radio; mide un cuarto de la longitud de onda a 437 MHz.', en: 'Half of the radio dipole; a quarter wavelength long at 437 MHz.' },
    material: { es: 'Cinta métrica de acero', en: 'Steel measuring tape' }, dims: '170 × 6 × 0,2 mm', masa: 2, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'sup' }),
  camara: ficha({ nombre: { es: 'Microcámara comercial', en: 'Commercial micro-camera' },
    funcion: { es: 'Una de las dos microcámaras COTS de la carga útil, para fotografiar Kenia y África oriental. La cara en la que va es supuesta.', en: 'One of the two COTS micro-cameras of the payload, to image Kenya and East Africa. Its face is assumed.' },
    material: { es: 'Sensor CMOS con lente de vidrio', en: 'CMOS sensor with glass lens' }, dims: '12 × 12 × 8 mm', masa: 8, nodo: NODO_ELEC, telem: NINGUNA, fuente: 'mix' }),
};
const fichaPanel = (c) => ({ nombre: { es: `Panel solar ${c.id}`, en: `Solar panel ${c.id}` },
  funcion: { es: 'Placa que lleva las células solares, el sensor solar y, por dentro, el termistor de la cara. Es uno de los seis nodos de cara del modelo térmico.', en: 'Board carrying the solar cells, the sun sensor and, on the inside, the face thermistor. One of the six face nodes of the thermal model.' },
  material: { es: 'FR-4, 1,6 mm', en: 'FR-4, 1.6 mm' }, dims: c.n[2] ? '83 × 83 × 1,6 mm' : '83 × 98 × 1,6 mm', masa: 40, nodo: NODO_CARA(c.id),
  telem: c.T === null ? { es: `sunSensor${c.sol}; termistor averiado`, en: `sunSensor${c.sol}; failed thermistor` } : { es: `sunSensor${c.sol}, solarPanelTemp${c.T}`, en: `sunSensor${c.sol}, solarPanelTemp${c.T}` }, fuente: 'mix' });
const fichaCelula = (c) => ({ nombre: { es: `Célula solar de silicio (${c.id})`, en: `Silicon solar cell (${c.id})` },
  funcion: { es: 'Célula de silicio fabricada en la Universidad de Nairobi, en prueba en órbita. Convierte en electricidad una fracción η ≈ 0,13 de la luz; el resto calienta el panel.', en: 'Silicon cell made at the University of Nairobi, tested in orbit. Converts a fraction η ≈ 0.13 of the light into electricity; the rest heats the panel.' },
  material: { es: 'Silicio monocristalino', en: 'Monocrystalline silicon' }, dims: c.n[2] ? '35 × 35 × 0,3 mm' : '36 × 80 × 0,3 mm', masa: 3, nodo: NODO_CARA(c.id), telem: NINGUNA, fuente: 'mix' });
const fichaSensor = (c) => ({ nombre: { es: `Sensor solar ${c.id}`, en: `Sun sensor ${c.id}` },
  funcion: { es: 'Fotodiodo cuya señal crece con el coseno del ángulo del Sol: da la iluminación de la cara. Si ningún sensor supera 122 cuentas, el satélite está en eclipse.', en: 'Photodiode whose signal grows with the cosine of the Sun angle: gives the face illumination. If no sensor exceeds 122 counts, the satellite is in eclipse.' },
  material: { es: 'Fotodiodo de silicio', en: 'Silicon photodiode' }, dims: '4 × 4 × 1,2 mm', masa: 0.2, nodo: NODO_CARA(c.id),
  telem: { es: `sunSensor${c.sol}`, en: `sunSensor${c.sol}` }, fuente: 'mix' });
const fichaTermistor = (c) => ({ nombre: { es: `Termistor ${c.id}`, en: `Thermistor ${c.id}` },
  funcion: c.T === null
    ? { es: 'Mide la temperatura del panel por dentro. El de esta cara está averiado y sus datos se descartan.', en: 'Measures the panel temperature from the inside. This face\'s one failed and its data are discarded.' }
    : { es: 'Mide la temperatura del panel por dentro, con un retardo de 2 a 3 min respecto al sensor solar de su cara.', en: 'Measures the panel temperature from the inside, lagging the face sun sensor by 2 to 3 min.' },
  material: { es: 'NTC', en: 'NTC' }, dims: '3 × 3 × 1,2 mm', masa: 0.1, nodo: NODO_CARA(c.id),
  telem: c.T === null ? { es: 'averiado', en: 'failed' } : { es: `solarPanelTemp${c.T}`, en: `solarPanelTemp${c.T}` }, fuente: 'pub' });

/* ---------- geometría (mm; Z hacia arriba) ---------- */

const COLORES = { alu: '#9aa3ab', aluOsc: '#3a3f44', pcb: '#2f6b3f', celula: '#1d2f6b', sensor: '#d9c27a', termistor: '#e07b39',
  bateria: '#4d7fb3', acero: '#c8ccd0', laton: '#c9a54a', iman: '#8d8f93', cinta: '#d8d8d8', camara: '#222', lente: '#5aa0c8', blindaje: '#b4b9bd' };

const piezas = [];
let siguiente = 0;
function caja(f, c, t, color, exp = [0, 0, 0], grupo = 'interior') {
  piezas.push({ id: siguiente++, f, tipo: 'caja', c, t, color, exp, grupo });
  return siguiente - 1;
}
function cilindro(f, c, r, h, eje, color, exp = [0, 0, 0], grupo = 'interior') {
  piezas.push({ id: siguiente++, f, tipo: 'cil', c, r, h, eje, color, exp, grupo });
  return siguiente - 1;
}
// Piezas pegadas a un panel (células, sensor, termistor, lentes): se dibujan justo después (capa 1, por fuera)
// o justo antes (capa −1, por dentro) que su panel, para que el orden por profundidad no las tape.
function adosar(id, padre, capa) { piezas[id].padre = padre; piezas[id].capa = capa; }
const panelDe = {};

function construir() {
  // estructura
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) caja(F.rail, [sx * 45.75, sy * 45.75, 0], [8.5, 8.5, 113.5], COLORES.aluOsc, [0, 0, 0], 'estructura');
  for (const sz of [-1, 1]) for (const s of [-1, 1]) {
    caja(F.marco, [0, s * 44.5, sz * 45.6], [83, 6, 6], COLORES.alu, [0, 0, 0], 'estructura');
    caja(F.marco, [s * 44.5, 0, sz * 45.6], [6, 83, 6], COLORES.alu, [0, 0, 0], 'estructura');
  }
  for (const [x, y] of [[-45.75, -45.75], [45.75, 45.75]]) cilindro(F.interruptor, [x, y, -57.75], 1.5, 2, 'z', COLORES.acero, [0, 0, 0], 'estructura');
  for (const [x, y] of [[45.75, -45.75], [-45.75, 45.75]]) cilindro(F.muelle, [x, y, 57.75], 1.5, 2, 'z', COLORES.acero, [0, 0, 0], 'estructura');
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) cilindro(F.varilla, [sx * 36, sy * 36, 0], 1.5, 82, 'z', COLORES.acero, [0, 0, 0], 'estructura');

  // caras
  for (const cara of CARAS) {
    const [nx, ny, nz] = cara.n;
    const lateral = nz === 0;
    const exp = cara.n.map((v) => v * (lateral ? 55 : 75));
    const fp = fichaPanel(cara), fc = fichaCelula(cara), fs = fichaSensor(cara), ft = fichaTermistor(cara);
    if (lateral) {
      const d = 49.2;
      const tam = nx ? [1.6, 83, 98] : [83, 1.6, 98];
      const pid = caja(fp, [nx * d, ny * d, 0], tam, COLORES.pcb, exp, 'panel');
      for (const s of [-1, 1]) {
        const lat = s * 19.5;
        const c = nx ? [nx * (d + 0.95), lat, -6] : [lat, ny * (d + 0.95), -6];
        adosar(caja(fc, c, nx ? [0.3, 36, 80] : [36, 0.3, 80], COLORES.celula, exp, 'panel'), pid, 1);
      }
      adosar(caja(fs, nx ? [nx * (d + 1.4), 0, 40] : [0, ny * (d + 1.4), 40], nx ? [1.2, 4, 4] : [4, 1.2, 4], COLORES.sensor, exp, 'panel'), pid, 1);
      adosar(caja(ft, nx ? [nx * (d - 1.4), 0, 0] : [0, ny * (d - 1.4), 0], nx ? [1.2, 3, 3] : [3, 1.2, 3], COLORES.termistor, exp, 'panel'), pid, -1);
      panelDe[cara.id] = pid;
    } else {
      const d = 49.45;
      const pid = caja(fp, [0, 0, nz * d], [83, 83, 1.6], COLORES.pcb, exp, 'panel');
      // +Z: cuatro células con el sensor solar en el centro; −Z: dos células y las lentes de las cámaras
      const celdas = nz > 0 ? [[-19.5, -19.5], [19.5, -19.5], [-19.5, 19.5], [19.5, 19.5]] : [[-19.5, -19.5], [19.5, -19.5]];
      for (const [x, y] of celdas) adosar(caja(fc, [x, y, nz * (d + 0.95)], [35, 35, 0.3], COLORES.celula, exp, 'panel'), pid, 1);
      adosar(caja(fs, nz > 0 ? [0, 0, nz * (d + 1.4)] : [0, 22, nz * (d + 1.4)], [3.5, 3.5, 1.2], COLORES.sensor, exp, 'panel'), pid, 1);
      adosar(caja(ft, [0, -14, nz * (d - 1.4)], [3, 3, 1.2], COLORES.termistor, exp, 'panel'), pid, -1);
      panelDe[cara.id] = pid;
    }
  }

  // cámaras en −Z (cara supuesta)
  for (const s of [-1, 1]) {
    caja(F.camara, [s * 18, 22, -44], [12, 12, 8], COLORES.camara, [0, 0, -75]);
    adosar(cilindro(F.camara, [s * 18, 22, -49.4], 4, 4, 'z', COLORES.lente, [0, 0, -75]), panelDe['−Z'], 1);
  }

  // pila de tarjetas (de abajo arriba)
  const e = (z) => [0, 0, z * 1.9];   // la pila se abre en vertical
  caja(F.bateriaTarjeta, [0, 0, -36], [82, 82, 1.6], COLORES.pcb, e(-36));
  for (const s of [-1, 1]) cilindro(F.bateria, [0, s * 11, -26], 9.2, 65, 'x', COLORES.bateria, e(-36));
  caja(F.eps, [0, 0, -13], [82, 82, 1.6], COLORES.pcb, e(-13));
  caja(F.obc, [0, 0, -4], [82, 82, 1.6], COLORES.pcb, e(-4));
  caja(F.tlm, [0, 0, 5], [82, 82, 1.6], COLORES.pcb, e(5));
  caja(F.radio, [0, 0, 14], [82, 82, 1.6], COLORES.pcb, e(14));
  caja(F.radio, [-10, -8, 16.8], [44, 34, 4], COLORES.blindaje, e(14));
  caja(F.adcs, [0, 0, 23], [82, 82, 1.6], COLORES.pcb, e(23));
  cilindro(F.rueda, [0, 0, 28.8], 12.5, 10, 'z', COLORES.laton, e(23));
  cilindro(F.iman, [26, 26, 31], 2, 14, 'z', COLORES.iman, e(23));
  caja(F.histeresis, [0, -28, 25], [60, 1.5, 1.5], COLORES.acero, e(23));
  caja(F.histeresis, [-28, 0, 26.6], [1.5, 60, 1.5], COLORES.acero, e(23));
  caja(F.antenaTarjeta, [0, 0, 40], [82, 82, 1.6], COLORES.pcb, e(40));
  // cada antena en cinco tramos, para que el orden por profundidad funcione al girar
  for (const s of [-1, 1]) for (let k = 0; k < 5; k++) caja(F.antena, [s * (50 + 17 + 34 * k), 0, 51.2], [34, 6, 0.3], COLORES.cinta, [0, 0, 75], 'antena');
}
construir();

/* ---------- polígonos ---------- */

function poligonosCaja(p) {
  const [cx, cy, cz] = p.c, [hx, hy, hz] = p.t.map((v) => v / 2);
  const v = (sx, sy, sz) => [cx + sx * hx, cy + sy * hy, cz + sz * hz];
  return [
    { n: [1, 0, 0], v: [v(1, -1, -1), v(1, 1, -1), v(1, 1, 1), v(1, -1, 1)] },
    { n: [-1, 0, 0], v: [v(-1, 1, -1), v(-1, -1, -1), v(-1, -1, 1), v(-1, 1, 1)] },
    { n: [0, 1, 0], v: [v(1, 1, -1), v(-1, 1, -1), v(-1, 1, 1), v(1, 1, 1)] },
    { n: [0, -1, 0], v: [v(-1, -1, -1), v(1, -1, -1), v(1, -1, 1), v(-1, -1, 1)] },
    { n: [0, 0, 1], v: [v(-1, -1, 1), v(1, -1, 1), v(1, 1, 1), v(-1, 1, 1)] },
    { n: [0, 0, -1], v: [v(-1, 1, -1), v(1, 1, -1), v(1, -1, -1), v(-1, -1, -1)] },
  ];
}
function poligonosCilindro(p, lados = 18) {
  // eje local w; u, v perpendiculares
  const ejes = { x: [[0, 1, 0], [0, 0, 1], [1, 0, 0]], y: [[0, 0, 1], [1, 0, 0], [0, 1, 0]], z: [[1, 0, 0], [0, 1, 0], [0, 0, 1]] }[p.eje];
  const [U, V, W] = ejes;
  const pt = (ang, s) => [0, 1, 2].map((k) => p.c[k] + p.r * (Math.cos(ang) * U[k] + Math.sin(ang) * V[k]) + s * p.h / 2 * W[k]);
  const out = [], arriba = [], abajo = [];
  for (let i = 0; i < lados; i++) {
    const a0 = 2 * Math.PI * i / lados, a1 = 2 * Math.PI * (i + 1) / lados, am = (a0 + a1) / 2;
    out.push({ n: [0, 1, 2].map((k) => Math.cos(am) * U[k] + Math.sin(am) * V[k]), v: [pt(a0, -1), pt(a1, -1), pt(a1, 1), pt(a0, 1)] });
    arriba.push(pt(a0, 1)); abajo.unshift(pt(a0, -1));
  }
  out.push({ n: W, v: arriba }, { n: W.map((x) => -x), v: abajo });
  return out;
}
for (const p of piezas) p.pol = p.tipo === 'caja' ? poligonosCaja(p) : poligonosCilindro(p);

/* ---------- visor ---------- */

function rgb(hex) { const n = parseInt(hex.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
const LUZ = (() => { const l = [-0.35, -0.75, 0.6]; const m = Math.hypot(...l); return l.map((x) => x / m); })();

export function iniciarModelo3D(raiz) {
  if (!raiz) return;
  const en = idioma() === 'en';
  const L = (o) => (o && (o[idioma()] ?? o.es)) ?? '';
  raiz.innerHTML = '';
  const h2 = document.createElement('h2'); h2.className = 'sec'; h2.textContent = u('titulo');
  const nota = document.createElement('p'); nota.className = 'nota'; nota.textContent = u('nota');
  const marco = document.createElement('div'); marco.className = 'visor3d';
  const canvas = document.createElement('canvas'); canvas.setAttribute('role', 'img'); canvas.setAttribute('aria-label', u('aria'));
  canvas.tabIndex = 0;
  const menu = document.createElement('div'); menu.className = 'menu3d'; menu.hidden = true; menu.setAttribute('role', 'dialog');
  const controles = document.createElement('div'); controles.className = 'controles3d';
  controles.innerHTML = `<label class="desliza"><span>${u('explosion')}</span><input type="range" min="0" max="1" step="0.01" value="0"></label>
    <label class="casilla"><input type="checkbox"> <span>${u('paneles')}</span></label>
    <div class="acciones"><button type="button" class="sec mini" data-a="mas" aria-label="${u('acercar')}">+</button><button type="button" class="sec mini" data-a="menos" aria-label="${u('alejar')}">−</button>
    <button type="button" class="sec mini" data-a="todo">${u('todo')}</button><button type="button" class="sec mini" data-a="reiniciar">${u('reiniciar')}</button></div>`;
  marco.append(canvas, menu);
  const leyenda = document.createElement('p'); leyenda.className = 'nota';
  const masa = piezas.reduce((s, p) => s + p.f.masa, 0) - F.radio.masa - F.camara.masa * 2 - F.antena.masa * 8;   // blindaje y lentes no suman
  leyenda.textContent = u('leyenda') + ' ' + u('masaTotal').replace('{m}', Math.round(masa));
  const lista = document.createElement('details'); lista.className = 'lista3d';
  const resumen = document.createElement('summary'); resumen.textContent = u('lista'); lista.append(resumen);
  const ul = document.createElement('ul'); lista.append(ul);
  const vistos = new Set();
  for (const p of piezas) {
    const nombre = L(p.f.nombre);
    if (vistos.has(nombre)) continue;
    vistos.add(nombre);
    const li = document.createElement('li'); const b = document.createElement('button'); b.type = 'button'; b.className = 'enlace'; b.textContent = nombre;
    b.addEventListener('click', () => { seleccion = p.id; mostrarFicha(p, null); dibujar(); });
    li.append(b); ul.append(li);
  }
  raiz.append(h2, nota, controles, marco, leyenda, lista);

  const est = { yaw: -0.65, pitch: 0.42, zoom: 1, explosion: 0 };
  const ocultas = new Set();
  let hover = null, seleccion = null, dibujados = [];

  const [desliza, casilla] = controles.querySelectorAll('input');
  desliza.addEventListener('input', () => { est.explosion = Number(desliza.value); dibujar(); });
  casilla.addEventListener('change', () => dibujar());
  controles.addEventListener('click', (ev) => {
    const a = ev.target.closest('button')?.dataset.a;
    if (a === 'mas') est.zoom = Math.min(4, est.zoom * 1.25);
    if (a === 'menos') est.zoom = Math.max(0.4, est.zoom / 1.25);
    if (a === 'todo') { ocultas.clear(); casilla.checked = false; }
    if (a === 'reiniciar') { Object.assign(est, { yaw: -0.65, pitch: 0.42, zoom: 1, explosion: 0 }); desliza.value = 0; ocultas.clear(); casilla.checked = false; seleccion = null; cerrarMenu(); }
    if (a) dibujar();
  });

  function visible(p) {
    if (ocultas.has(p.id)) return false;
    if (casilla.checked && (p.grupo === 'panel' || p.grupo === 'antena')) return false;
    return true;
  }

  function dibujar() {
    const dpr = window.devicePixelRatio || 1;
    const ancho = canvas.clientWidth || 600, alto = canvas.clientHeight || 420;
    canvas.width = Math.round(ancho * dpr); canvas.height = Math.round(alto * dpr);
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, ancho, alto);
    const css = getComputedStyle(canvas);
    const marca = css.getPropertyValue('--marca-claro').trim() || '#7fb3ff';
    const cy = Math.cos(est.yaw), sy = Math.sin(est.yaw), cp = Math.cos(est.pitch), sp = Math.sin(est.pitch);
    const rot = ([x, y, z]) => { const x1 = cy * x - sy * y, y1 = sy * x + cy * y; return [x1, cp * y1 - sp * z, sp * y1 + cp * z]; };
    const D = 900, F0 = Math.min(ancho, alto) * 3.4 * est.zoom;
    const proy = (v) => { const d = D + v[1]; return [ancho / 2 + F0 * v[0] / d, alto / 2 - F0 * v[2] / d, d]; };
    const caras = [];
    // profundidad del centro de cada panel (para ordenar las piezas adosadas)
    const profPanel = {};
    for (const p of piezas) if (p.grupo === 'panel' && p.padre === undefined) {
      const off = p.exp.map((x) => x * est.explosion);
      profPanel[p.id] = rot([p.c[0] + off[0], p.c[1] + off[1], p.c[2] + off[2]])[1];
    }
    for (const p of piezas) {
      if (!visible(p)) continue;
      const off = p.exp.map((x) => x * est.explosion);
      for (const q of p.pol) {
        const n = rot(q.n);
        const vv = q.v.map((w) => rot([w[0] + off[0], w[1] + off[1], w[2] + off[2]]));
        const c = vv.reduce((a, w) => [a[0] + w[0], a[1] + w[1], a[2] + w[2]], [0, 0, 0]).map((x) => x / vv.length);
        if (n[0] * c[0] + n[1] * (c[1] + D) + n[2] * c[2] >= 0) continue;   // cara trasera
        const s = vv.map(proy);
        const d = p.padre !== undefined && profPanel[p.padre] !== undefined ? profPanel[p.padre] - 0.01 * p.capa
          : profPanel[p.id] !== undefined ? profPanel[p.id] : c[1];
        caras.push({ p, s, d, luz: 0.38 + 0.62 * Math.max(0, n[0] * LUZ[0] + n[1] * LUZ[1] + n[2] * LUZ[2]) });
      }
    }
    caras.sort((a, b) => b.d - a.d);
    for (const f of caras) {
      const [r, g, b] = rgb(f.p.color);
      const k = f.luz * (f.p.id === seleccion ? 1.25 : 1);
      ctx.beginPath(); f.s.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath();
      ctx.fillStyle = `rgb(${Math.min(255, r * k) | 0},${Math.min(255, g * k) | 0},${Math.min(255, b * k) | 0})`;
      ctx.fill();
      ctx.strokeStyle = f.p.id === hover || f.p.id === seleccion ? marca : 'rgba(0,0,0,.35)';
      ctx.lineWidth = f.p.id === hover || f.p.id === seleccion ? 1.6 : 0.5;
      ctx.stroke();
    }
    dibujados = caras;
    // triedro de ejes
    const o = [46, alto - 40];
    for (const [eje, v, col] of [['X', [1, 0, 0], '#e06c6c'], ['Y', [0, 1, 0], '#7fd49b'], ['Z', [0, 0, 1], '#7fb3ff']]) {
      const w = rot(v); const x = o[0] + 26 * w[0], y = o[1] - 26 * w[2];
      ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(...o); ctx.lineTo(x, y); ctx.stroke();
      ctx.fillStyle = col; ctx.font = '12px system-ui, sans-serif'; ctx.fillText('+' + eje, x + 3, y + 4);
    }
  }

  function dentro(px, py, s) {
    let c = false;
    for (let i = 0, j = s.length - 1; i < s.length; j = i++) {
      const [xi, yi] = s[i], [xj, yj] = s[j];
      if ((yi > py) !== (yj > py) && px < (xj - xi) * (py - yi) / (yj - yi) + xi) c = !c;
    }
    return c;
  }
  function elegir(ev) {
    const r = canvas.getBoundingClientRect();
    const x = ev.clientX - r.left, y = ev.clientY - r.top;
    for (let i = dibujados.length - 1; i >= 0; i--) if (dentro(x, y, dibujados[i].s)) return dibujados[i].p;
    return null;
  }

  function fila(dl, k, v) {
    if (!v || v === '—') return;
    const dt = document.createElement('dt'); dt.textContent = u(k);
    const dd = document.createElement('dd'); dd.textContent = v;
    dl.append(dt, dd);
  }
  function mostrarFicha(p, ev) {
    const f = p.f;
    menu.innerHTML = '';
    const tit = document.createElement('h3'); tit.textContent = L(f.nombre);
    const etiqueta = document.createElement('span'); etiqueta.className = 'fuente3d ' + f.fuente;
    etiqueta.textContent = u(f.fuente);
    const dl = document.createElement('dl');
    fila(dl, 'funcion', L(f.funcion)); fila(dl, 'material', L(f.material)); fila(dl, 'dims', en ? f.dims.replace(/,/g, '.') : f.dims);
    fila(dl, 'masa', (en ? String(f.masa) : String(f.masa).replace('.', ',')) + ' g');
    fila(dl, 'nodo', L(f.nodo)); fila(dl, 'telem', L(f.telem));
    const acc = document.createElement('div'); acc.className = 'acciones';
    for (const [k, fn] of [['ocultar', () => { ocultas.add(p.id); }], ['aislar', () => { piezas.forEach((q) => { if (q.f !== p.f) ocultas.add(q.id); else ocultas.delete(q.id); }); casilla.checked = false; }],
      ['todo', () => { ocultas.clear(); casilla.checked = false; }], ['cerrar', () => {}]]) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'sec mini'; b.textContent = u(k);
      b.addEventListener('click', () => { fn(); cerrarMenu(); dibujar(); });
      acc.append(b);
    }
    menu.append(tit, etiqueta, dl, acc);
    menu.hidden = false;
    const rm = marco.getBoundingClientRect();
    let x = ev ? ev.clientX - rm.left + 8 : 12, y = ev ? ev.clientY - rm.top + 8 : 12;
    menu.style.left = '0px'; menu.style.top = '0px';
    const mw = menu.offsetWidth, mh = menu.offsetHeight;
    x = Math.max(4, Math.min(x, rm.width - mw - 4)); y = Math.max(4, Math.min(y, rm.height - mh - 4));
    menu.style.left = x + 'px'; menu.style.top = y + 'px';
    if (!ev) marco.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    menu.querySelector('button').focus({ preventScroll: true });
  }
  function cerrarMenu() { menu.hidden = true; seleccion = null; }

  // interacción
  let arrastre = null, pulsacion = null;
  canvas.addEventListener('contextmenu', (ev) => {
    ev.preventDefault();
    const p = elegir(ev);
    if (p) { seleccion = p.id; mostrarFicha(p, ev); } else cerrarMenu();
    dibujar();
  });
  canvas.addEventListener('pointerdown', (ev) => {
    if (ev.button !== 0) return;
    arrastre = { x: ev.clientX, y: ev.clientY, yaw: est.yaw, pitch: est.pitch, movido: false };
    canvas.setPointerCapture(ev.pointerId);
    if (ev.pointerType !== 'mouse') {
      clearTimeout(pulsacion);
      pulsacion = setTimeout(() => {
        if (arrastre && !arrastre.movido) { const p = elegir(ev); if (p) { seleccion = p.id; mostrarFicha(p, ev); dibujar(); } arrastre = null; }
      }, 550);
    }
  });
  canvas.addEventListener('pointermove', (ev) => {
    if (arrastre) {
      const dx = ev.clientX - arrastre.x, dy = ev.clientY - arrastre.y;
      if (Math.abs(dx) + Math.abs(dy) > 4) { arrastre.movido = true; clearTimeout(pulsacion); }
      est.yaw = arrastre.yaw + dx * 0.01;
      est.pitch = Math.max(-1.5, Math.min(1.5, arrastre.pitch + dy * 0.01));
      dibujar();
    } else if (ev.pointerType === 'mouse') {
      const p = elegir(ev); const id = p ? p.id : null;
      if (id !== hover) { hover = id; canvas.style.cursor = p ? 'context-menu' : 'grab'; dibujar(); }
    }
  });
  const soltar = () => { clearTimeout(pulsacion); if (arrastre && !arrastre.movido && !menu.hidden) cerrarMenu(), dibujar(); arrastre = null; };
  canvas.addEventListener('pointerup', soltar);
  canvas.addEventListener('pointercancel', soltar);
  canvas.addEventListener('pointerleave', () => { if (hover !== null) { hover = null; dibujar(); } });
  canvas.addEventListener('wheel', (ev) => {
    ev.preventDefault();
    est.zoom = Math.max(0.4, Math.min(4, est.zoom * Math.exp(-ev.deltaY * 0.0012)));
    dibujar();
  }, { passive: false });
  canvas.addEventListener('keydown', (ev) => {
    const paso = 0.1;
    if (ev.key === 'ArrowLeft') est.yaw -= paso; else if (ev.key === 'ArrowRight') est.yaw += paso;
    else if (ev.key === 'ArrowUp') est.pitch = Math.max(-1.5, est.pitch - paso); else if (ev.key === 'ArrowDown') est.pitch = Math.min(1.5, est.pitch + paso);
    else if (ev.key === '+') est.zoom = Math.min(4, est.zoom * 1.2); else if (ev.key === '-') est.zoom = Math.max(0.4, est.zoom / 1.2);
    else return;
    ev.preventDefault(); dibujar();
  });
  document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && !menu.hidden) { cerrarMenu(); dibujar(); } });
  new ResizeObserver(() => dibujar()).observe(canvas);
  dibujar();
}

export const _piezas = piezas;   // para pruebas
