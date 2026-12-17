// Gráficas de dispersión en <canvas> con eje X de fechas, uno o dos ejes Y, leyenda y rectas de tendencia.
// Código propio, sin bibliotecas. Los colores de ejes y texto salen de las variables CSS de la página.

const MARGEN = { izq: 62, der: 62, arr: 34, aba: 36 };
const DIA = 86400;

/** Paleta apta para daltonismo (Okabe-Ito), legible sobre fondo oscuro y claro. */
export const COLORES = { fijo: '#E69F00', altitud: '#56B4E9', completo: '#CC79A7', altitudKm: '#56B4E9', beta: '#E69F00' };

function estilos(canvas) {
  const css = getComputedStyle(canvas);
  const v = (n, d) => css.getPropertyValue(n).trim() || d;
  return { tinta: v('--tinta', '#222'), suave: v('--suave', '#555'), linea: v('--linea', '#ccc'), fuente: css.fontFamily || 'sans-serif' };
}

/** Prepara el lienzo al tamaño CSS y la densidad de píxeles de la pantalla. */
function prepararLienzo(canvas) {
  const ancho = canvas.clientWidth || 600;
  const alto = ancho < 520 ? 280 : 340;
  const dpr = globalThis.devicePixelRatio || 1;
  canvas.width = Math.round(ancho * dpr);
  canvas.height = Math.round(alto * dpr);
  canvas.style.height = alto + 'px';
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, ancho, alto);
  return { ctx, ancho, alto };
}

/** Marcas "redondas" (1, 2, 2.5, 5 x 10^k) entre a y b. */
export function marcasRedondas(a, b, cuantas = 5) {
  if (!(b > a)) return [a];
  const bruto = (b - a) / cuantas;
  const pot = 10 ** Math.floor(Math.log10(bruto));
  const paso = [1, 2, 2.5, 5, 10].map((m) => m * pot).find((p) => p >= bruto);
  const lista = [];
  for (let v = Math.ceil(a / paso) * paso; v <= b + paso * 1e-9; v += paso) lista.push(+v.toPrecision(12));
  return lista;
}

/** Marcas de fecha al principio de mes (cada 1, 2, 3, 6 o 12 meses), en UTC. */
export function marcasFecha(a, b, maximo = 7) {
  const meses = (b - a) / (30.44 * DIA);
  const paso = [1, 2, 3, 6, 12, 24].find((p) => meses / p <= maximo) || 48;
  const d = new Date(a * 1000);
  let anio = d.getUTCFullYear(), mes = Math.ceil((d.getUTCMonth() + (d.getUTCDate() > 1 ? 1 : 0)) / paso) * paso;
  const lista = [];
  for (;;) {
    const t = Date.UTC(anio, mes, 1) / 1000;
    if (t > b) break;
    if (t >= a) lista.push(t);
    mes += paso;
  }
  return lista;
}

function rangoRobusto(valores, recorte) {
  const o = Float64Array.from(valores.filter(Number.isFinite)).sort();
  if (!o.length) return [0, 1];
  const q = (p) => o[Math.min(o.length - 1, Math.max(0, Math.round(p * (o.length - 1))))];
  let [a, b] = recorte ? [q(0.01), q(0.99)] : [o[0], o[o.length - 1]];
  if (a === b) { a -= 1; b += 1; }
  const pad = 0.06 * (b - a);
  return [a - pad, b + pad];
}

function escalas(cfg, ancho, alto) {
  const xs = cfg.series.flatMap((s) => s.x);
  const [x0, x1] = rangoRobusto(xs, false);
  const area = { x: MARGEN.izq, y: MARGEN.arr, w: ancho - MARGEN.izq - (cfg.ejeDer ? MARGEN.der : 18), h: alto - MARGEN.arr - MARGEN.aba };
  const ejes = {};
  for (const lado of ['izq', 'der']) {
    const ys = cfg.series.filter((s) => (s.eje || 'izq') === lado).flatMap((s) => s.y);
    if (ys.length) ejes[lado] = rangoRobusto(ys, cfg.recortar);
  }
  const ex = (x) => area.x + (x - x0) / (x1 - x0) * area.w;
  const ey = (lado) => (y) => area.y + area.h - (y - ejes[lado][0]) / (ejes[lado][1] - ejes[lado][0]) * area.h;
  return { area, x0, x1, ejes, ex, ey };
}

function dibujarEjes(ctx, e, cfg, est, idioma) {
  const { area } = e;
  ctx.strokeStyle = est.linea; ctx.fillStyle = est.suave; ctx.lineWidth = 1;
  ctx.font = `12px ${est.fuente}`;
  ctx.textAlign = 'center'; ctx.textBaseline = 'top';
  const estrecha = area.w < 480;
  const formato = { month: 'short', year: estrecha ? '2-digit' : 'numeric', timeZone: 'UTC' };
  for (const t of marcasFecha(e.x0, e.x1, Math.max(2, Math.floor(area.w / (estrecha ? 62 : 80))))) {
    const x = e.ex(t);
    linea(ctx, x, area.y, x, area.y + area.h);
    const texto = new Date(t * 1000).toLocaleDateString(idioma === 'en' ? 'en-GB' : 'es-ES', formato);
    ctx.fillText(texto, x, area.y + area.h + 6);
  }
  ejeY(ctx, e, 'izq', area.x - 6, 'right', cfg.ejeIzq, est, true);
  if (cfg.ejeDer && e.ejes.der) ejeY(ctx, e, 'der', area.x + area.w + 6, 'left', cfg.ejeDer, est, false);
  ctx.strokeStyle = est.suave;
  ctx.strokeRect(area.x, area.y, area.w, area.h);
}

function ejeY(ctx, e, lado, xTexto, alineado, titulo, est, rejilla) {
  const [a, b] = e.ejes[lado];
  const ey = e.ey(lado);
  ctx.textAlign = alineado; ctx.textBaseline = 'middle'; ctx.fillStyle = est.suave;
  const marcas = marcasRedondas(a, b);
  const dec = decimales(marcas);
  for (const v of marcas) {
    if (rejilla) { ctx.strokeStyle = est.linea; linea(ctx, e.area.x, ey(v), e.area.x + e.area.w, ey(v)); }
    ctx.fillText(v.toFixed(dec), xTexto, ey(v));
  }
  ctx.save();
  ctx.translate(lado === 'izq' ? 14 : e.area.x + e.area.w + MARGEN.der - 12, e.area.y + e.area.h / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = est.tinta;
  ctx.fillText(titulo, 0, 0);
  ctx.restore();
}

function decimales(marcas) {
  if (marcas.length < 2) return 2;
  const paso = Math.abs(marcas[1] - marcas[0]);
  return Math.max(0, Math.min(4, -Math.floor(Math.log10(paso) + 1e-9) + (String(paso).includes('25') ? 1 : 0)));
}

function linea(ctx, x0, y0, x1, y1) {
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
}

/** Marcador con forma distinta por serie (no depender solo del color). */
function marcador(ctx, forma, x, y, r) {
  ctx.beginPath();
  if (forma === 'cuadrado') ctx.rect(x - r, y - r, 2 * r, 2 * r);
  else if (forma === 'triangulo') { ctx.moveTo(x, y - 1.2 * r); ctx.lineTo(x + 1.1 * r, y + 0.8 * r); ctx.lineTo(x - 1.1 * r, y + 0.8 * r); ctx.closePath(); }
  else ctx.arc(x, y, r, 0, 2 * Math.PI);
  ctx.fill();
}

function dibujarSerie(ctx, e, s) {
  const ey = e.ey(s.eje || 'izq');
  ctx.save();
  ctx.beginPath(); ctx.rect(e.area.x, e.area.y, e.area.w, e.area.h); ctx.clip();
  ctx.fillStyle = s.color; ctx.globalAlpha = s.opacidad ?? 0.7;
  for (let i = 0; i < s.x.length; i++) if (Number.isFinite(s.y[i])) marcador(ctx, s.forma, e.ex(s.x[i]), ey(s.y[i]), s.radio ?? 2.6);
  ctx.globalAlpha = 1;
  if (s.recta) {
    ctx.strokeStyle = s.color; ctx.lineWidth = 2.5;
    linea(ctx, e.ex(e.x0), ey(s.recta(e.x0)), e.ex(e.x1), ey(s.recta(e.x1)));
  }
  ctx.restore();
}

function dibujarLeyenda(ctx, cfg, est, ancho) {
  ctx.font = `13px ${est.fuente}`; ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
  let x = MARGEN.izq;
  const y = 14;
  for (const s of cfg.series) {
    ctx.fillStyle = s.color;
    marcador(ctx, s.forma, x + 5, y, 4.5);
    ctx.fillStyle = est.tinta;
    ctx.fillText(s.nombre, x + 14, y);
    x += 28 + ctx.measureText(s.nombre).width;
    if (x > ancho - 40) break;
  }
}

/** Dibuja la gráfica. cfg: { series: [{nombre, color, forma, x[], y[], eje, recta(x)}], ejeIzq, ejeDer, recortar }. */
export function dibujar(canvas, cfg, idioma = 'es') {
  const { ctx, ancho, alto } = prepararLienzo(canvas);
  const est = estilos(canvas);
  const e = escalas(cfg, ancho, alto);
  dibujarEjes(ctx, e, cfg, est, idioma);
  cfg.series.forEach((s) => dibujarSerie(ctx, e, s));
  dibujarLeyenda(ctx, cfg, est, ancho);
}
