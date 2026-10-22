// Genera los JSON SIMULADOS de front/public/mock/ para el centro de mando.
//
//   node scripts/generar-mocks.mjs        (o: npm run mocks)
//
// - Universo: docs/universo-ia-v0.csv (184 tickers) + anillos de FUNCIONAL §6.5.
// - Grafo: aristas semilla de docs/investigacion/12-ecosistema-ia.md §C.3 (transcritas abajo).
// - Todo lo demás (precios, velas, señales, posiciones, riesgo, laboratorio, gasto) es SINTÉTICO:
//   determinista (semilla fija) y marcado con meta.simulado = true. Los precios NO son reales.
// Sin red ni dependencias: solo Node.

import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const AQUI = dirname(fileURLToPath(import.meta.url));
const FRONT = join(AQUI, '..');
const RAIZ = join(FRONT, '..');
const SALIDA = join(FRONT, 'public', 'mock');
const SESION = '2026-10-21'; // última sesión simulada (miércoles)
const GENERADO = '2026-10-21T23:00:00-04:00';
const N_SESIONES = 160;

const meta = (origen, nota) => ({
  simulado: true,
  generado: GENERADO,
  origen: `mock/${origen}`,
  nota: nota ?? 'DATOS SIMULADOS para diseñar la UI; no son precios ni resultados reales.',
});

// ---------- azar determinista ----------
function hash(s) {
  let h = 2166136261;
  for (const ch of s) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
  return h >>> 0;
}
function mulberry32(a) {
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const normal = (rnd) => {
  const u = Math.max(rnd(), 1e-12);
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rnd());
};
const r2 = (x) => Math.round(x * 100) / 100;
// Desfase de Nueva York (horario de verano de EE.UU.: 2.º domingo de marzo al 1.er domingo de noviembre).
function desfaseEt(fecha) {
  const [a, m, d] = fecha.split('-').map(Number);
  const domingo = (mes, n) => 1 + ((7 - new Date(Date.UTC(a, mes - 1, 1)).getUTCDay()) % 7) + 7 * (n - 1);
  if (m < 3 || m > 11) return '-05:00';
  if (m > 3 && m < 11) return '-04:00';
  if (m === 3) return d >= domingo(3, 2) ? '-04:00' : '-05:00';
  return d < domingo(11, 1) ? '-04:00' : '-05:00';
}
const isoEt = (fecha, hora) => `${fecha}T${hora}${desfaseEt(fecha)}`;
const r4 = (x) => Math.round(x * 10000) / 10000;

// ---------- calendario sintético (días hábiles menos feriados NYSE 2026 del rango) ----------
const FERIADOS = new Set(['2026-05-25', '2026-06-19', '2026-07-03', '2026-09-07']);
function sesionesHasta(fin, n) {
  const out = [];
  const d = new Date(`${fin}T12:00:00Z`);
  while (out.length < n) {
    const iso = d.toISOString().slice(0, 10);
    const dow = d.getUTCDay();
    if (dow !== 0 && dow !== 6 && !FERIADOS.has(iso)) out.push(iso);
    d.setUTCDate(d.getUTCDate() - 1);
  }
  return out.reverse();
}
const SESIONES = sesionesHasta(SESION, N_SESIONES);

// ---------- universo ----------
function leerCsv(ruta) {
  const lineas = readFileSync(ruta, 'utf8').trim().split(/\r?\n/);
  const cab = lineas.shift().split(',');
  return lineas.map((l) => {
    // las notas pueden traer comas: las primeras 7 columnas no; el resto es la nota
    const partes = l.split(',');
    const fila = {};
    cab.forEach((c, i) => (fila[c] = i < cab.length - 1 ? partes[i] : partes.slice(i).join(',')));
    return fila;
  });
}

const CONTEXTO = new Set(['SPY', 'QQQ', 'SMH', 'XLU', 'GRID']);
function anilloDe(f) {
  if (CONTEXTO.has(f.ticker)) return 'contexto';
  const capaNucleo = /^L(0[1-9]|1[0-3])_/.test(f.capa) || f.capa === 'ETF';
  if (capaNucleo && (f.prioridad === 'P0' || f.prioridad === 'P1')) return 'nucleo';
  return 'periferia';
}

const csv = leerCsv(join(RAIZ, 'docs', 'universo-ia-v0.csv'));

// beta al mercado y al factor "cadena IA" por capa (sintético)
const PERFIL = {
  L01_nube: [1.1, 0.6], L02_diseno: [1.3, 1.0], L03_memoria: [1.3, 1.0], L04_foundry: [1.2, 0.9],
  L05_equipo: [1.3, 0.9], L06_materiales: [1.0, 0.3], L07_redes: [1.3, 0.9], L08_servidores: [1.3, 0.8],
  L09_energia: [0.8, 0.5], L10_red_electrica: [1.0, 0.5], L11_enfriamiento: [1.1, 0.6], L12_agua: [0.7, 0.1],
  L13_reits: [0.8, 0.3], L14_software: [1.2, 0.4], L14_perdedores: [1.0, -0.3], ETF: [1.0, 0.4],
  ESPACIO: [1.5, 0.3],
};
const VOL_TAMANO = { mega: 0.016, large: 0.021, mid: 0.028, small: 0.036, ETF: 0.011 };
const PRECIO_TAMANO = { mega: [180, 700], large: [70, 320], mid: [25, 140], small: [4, 40], ETF: [30, 560] };
// capas que "reciben" el evento sintético del último día (dónde pegó la noticia simulada)
const CHOQUE_ULTIMO_DIA = { L04_foundry: 0.035, L02_diseno: 0.022, L05_equipo: 0.028, L03_memoria: 0.03 };

const rndMercado = mulberry32(hash('mercado'));
const rndIa = mulberry32(hash('factor-ia'));
const fMercado = SESIONES.map(() => 0.0004 + 0.008 * normal(rndMercado));
const fIa = SESIONES.map(() => 0.0006 + 0.008 * normal(rndIa));

function generarVelas(ticker, capa, tamano, desde = 0) {
  const rnd = mulberry32(hash(ticker));
  const [b, bi] = PERFIL[capa] ?? [1, 0.3];
  const etfIa = capa === 'ETF' && /SMH|SOXX|SOXQ|PSI|XSD|AIQ|ARTY|CHAT|BOTZ|AIPO|DTCR|RACK/.test(ticker);
  const betaIa = etfIa ? 0.9 : capa === 'ETF' && ticker === 'SPY' ? 0 : bi;
  const vol = VOL_TAMANO[tamano] ?? 0.02;
  const [pmin, pmax] = PRECIO_TAMANO[tamano] ?? [20, 200];
  let c = pmin + (pmax - pmin) * rnd();
  const velas = [];
  for (let i = desde; i < SESIONES.length; i++) {
    let ret = b * fMercado[i] + betaIa * fIa[i] + vol * 0.8 * normal(rnd);
    if (i === SESIONES.length - 1 && CHOQUE_ULTIMO_DIA[capa]) ret += CHOQUE_ULTIMO_DIA[capa];
    if (ticker === 'TSM' && i === SESIONES.length - 1) ret += 0.02;
    const o = c * (1 + 0.004 * normal(rnd));
    const cierre = Math.max(0.5, c * (1 + ret));
    const h = Math.max(o, cierre) * (1 + Math.abs(0.006 * normal(rnd)));
    const l = Math.min(o, cierre) * (1 - Math.abs(0.006 * normal(rnd)));
    const v = Math.round((tamano === 'small' ? 8e5 : tamano === 'mid' ? 2e6 : 9e6) * (0.6 + rnd()));
    velas.push({ t: SESIONES[i], o: r2(o), h: r2(h), l: r2(l), c: r2(cierre), v });
    c = cierre;
  }
  return velas;
}

rmSync(SALIDA, { recursive: true, force: true });
mkdirSync(join(SALIDA, 'velas'), { recursive: true });
const escribir = (ruta, datos) => writeFileSync(join(SALIDA, ruta), JSON.stringify(datos));

const velasPor = {};
const instrumentos = csv.map((f) => {
  const velas = generarVelas(f.ticker, f.capa, f.tamano);
  velasPor[f.ticker] = velas;
  const ult = velas.at(-1).c;
  const prev = velas.at(-2).c;
  const anillo = anilloDe(f);
  return {
    ticker: f.ticker,
    nombre: f.nombre,
    capa: f.capa,
    anillo,
    prioridad: f.prioridad,
    sicMx: f.sic_mx,
    liquidez: f.liquidez_aprox_usd_dia,
    nota: f.nota,
    precio: ult,
    variacionPct: r2(((ult - prev) / prev) * 100),
    rol: anillo === 'contexto' ? 'control' : anillo === 'nucleo' ? 'operable' : 'observado',
  };
});

// Periferia lateral agregada por FUNCIONAL §6.5 (no está en el CSV)
const idxSpcx = SESIONES.indexOf('2026-06-12');
velasPor.SPCX = generarVelas('SPCX', 'ESPACIO', 'large', idxSpcx);
{
  const v = velasPor.SPCX;
  instrumentos.push({
    ticker: 'SPCX', nombre: 'SpaceX', capa: 'ESPACIO', anillo: 'periferia', prioridad: '-', sicMx: 'por verificar',
    liquidez: 'por verificar', nota: 'cotiza desde 2026-06-12 (CLAUDE.md regla 5); periferia lateral: se observa, no se opera',
    precio: v.at(-1).c, variacionPct: r2(((v.at(-1).c - v.at(-2).c) / v.at(-2).c) * 100), rol: 'observado',
  });
}
for (const [ticker, nombre] of [['OPENAI', 'OpenAI (privada)'], ['ANTHROPIC', 'Anthropic (privada)']]) {
  instrumentos.push({
    ticker, nombre, capa: 'PRIVADA', anillo: 'periferia', prioridad: '-', sicMx: 'no cotiza', liquidez: '-',
    nota: 'nodo observado sin precio; sus eventos llegan por comunicados y 8-K/6-K de contrapartes',
    precio: null, variacionPct: null, rol: 'observado',
  });
}

for (const [t, velas] of Object.entries(velasPor)) {
  escribir(`velas/${t}.json`, { meta: meta(`velas/${t}.json`, 'Velas SINTÉTICAS (paseo aleatorio con factores); no son precios reales.'), ticker: t, velas });
}
escribir('universo.json', {
  meta: meta('universo.json', 'Universo real de docs/universo-ia-v0.csv (con sesgo de selección, FUNCIONAL §6.4); precios y variaciones SINTÉTICOS.'),
  sesion: SESION,
  instrumentos,
});

// ---------- grafo (investigacion/12 §C.3; sentido = quien vende -> quien compra) ----------
// [fila, origen, destino, tipo, tipoTexto, que, anuncio, fecha, aprox, fuente, etiqueta]
const A = [
  [1, 'CEG', 'MSFT', 'energia', 'energía', 'PPA 20 años, reinicio de TMI-1 (Crane), ~835 MW, ~2028', '2024-09-20', '2024-09-20', false, '[43]', 'E'],
  [2, 'TLN', 'AMZN', 'energia', 'venta de activo/energía', 'Campus Cumulus (960 MW) en Susquehanna por 650 M USD', '2024-03-04', '2024-03-04', false, '[44]', 'NV'],
  [3, 'TLN', 'AMZN', 'energia', 'energía', 'PPA ampliado 1,920 MW hasta 2042; front-of-meter', '2025-06-11', '2025-06-11', false, '[45]', 'E'],
  [4, 'CEG', 'META', 'energia', 'energía', 'VPPA 20 años, Clinton 1,121 MW, desde jun-2027', '2025-06-03', '2025-06-03', false, '[46]', 'E'],
  [5, 'VST', 'AMZN', 'energia', 'energía', 'PPA 20 años, 1,200 MW de Comanche Peak; el 8-K lo esconde, el 10-K FY25 lo nombra', '2025-09-29', '2025-09-29', false, '[47] †', 'E'],
  [6, 'VST', 'META', 'energia', 'energía', '2 PPAs de 20 años, 2,609 MW (2,176 operativos + 433 de uprates)', '2026-01-09', '2026-01-09', false, '[48] †', 'E'],
  [7, 'OKLO', 'META', 'energia', 'energía/financiamiento', 'Campus 1.2 GW en Ohio, Meta prepaga', '2026-01-09', '2026-01-09', false, '[49]', 'NV'],
  [8, 'TerraPower', 'META', 'energia', 'energía', 'Hasta 8 Natrium, ~2.8 GW', '2026-01-09', '2026-01-09', false, '[50]', 'NV'],
  [9, 'Kairos', 'GOOGL', 'energia', 'energía', 'Marco de 500 MW de SMR al 2035', '2024-10-14', '2024-10-14', false, 'memoria', 'NV'],
  [10, 'Kairos', 'TVA', 'energia', 'energía', 'Hermes 2, hasta 50 MW ~2030 (Kairos → TVA → GOOGL)', '2025-08-18', '2025-08-18', false, '[51]', 'NV'],
  [10, 'TVA', 'GOOGL', 'energia', 'energía', 'Hermes 2, hasta 50 MW ~2030 (Kairos → TVA → GOOGL)', '2025-08-18', '2025-08-18', false, '[51]', 'NV'],
  [11, 'NEE', 'GOOGL', 'energia', 'energía', 'PPA 25 años, reinicio de Duane Arnold (~615 MW) ~2029', '2025-10-27', '2025-10-27', false, '[52]', 'E'],
  [12, 'GOOGL', 'Elementl', 'inversion', 'inversión', 'Capital para 3 sitios nucleares ≥600 MW', '2025-05-07', '2025-05-07', false, '[53]', 'E'],
  [13, 'AMZN', 'X-energy', 'inversion', 'inversión', 'Ronda de ~500 M USD; >5 GW a 2039', '2024-10-16', '2024-10-16', false, '[54]', 'NV'],
  [14, 'Energy Northwest', 'AMZN', 'energia', 'energía', '4 Xe-100, 320-960 MW', '2024-10-16', '2024-10-16', false, '[54]', 'NV'],
  [15, 'D', 'AMZN', 'energia', 'energía (MOU)', 'SMR de ~300 MW en North Anna', '2024-10-16', '2024-10-16', false, '[54]', 'NV'],
  [16, 'BEP', 'MSFT', 'energia', 'energía', 'Marco de 10.5 GW renovables 2026-2030', '2024-05', '2024-05-01', true, 'memoria', 'NV'],
  [17, 'BEP', 'GOOGL', 'energia', 'energía', 'Hasta 3 GW hidro', '2025-07', '2025-07-01', true, 'memoria', 'NV'],
  [18, 'GOOGL', 'Intersect Power', 'adquisicion', 'adquisición', '4.75 mil M USD', '2025-12-22', '2025-12-22', false, '[55]', 'NV'],
  [19, 'CEG', 'Calpine', 'fusion', 'fusión', '~26.6 mil M con deuda; cerró 2026-01-07', '2025-01 / 2026-01-07', '2025-01-01', true, '[56]', 'E'],
  [20, 'NRG', 'LS Power', 'adquisicion', 'adquisición', '~12 mil M USD, 13 GW de gas', '2025-05', '2025-05-01', true, '[57]', 'NV'],
  [21, 'GEV', 'NRG', 'proveedor', 'proveedor', '5.4 GW de ciclos combinados al 2032 (GEV + Kiewit)', '2025', '2025-01-01', true, '[58]', 'NV'],
  [21, 'Kiewit', 'NRG', 'proveedor', 'proveedor', '5.4 GW de ciclos combinados al 2032 (GEV + Kiewit)', '2025', '2025-01-01', true, '[58]', 'NV'],
  [22, 'GEV', 'Clientes de gas', 'proveedor', 'proveedor', 'Backlog + reservas 116 GW (53 firme + 63 reservas) al 2T26', '2026-07-22', '2026-07-22', false, '[60]', 'E'],
  [23, 'BE', 'ORCL', 'proveedor', 'proveedor', '1.2 GW en firme, ampliable a 2.8 GW', '2025-07 / 2026-04-13', '2025-07-01', true, '[59]', 'NV'],
  [24, 'BE', 'AEP', 'proveedor', 'proveedor', 'Hasta 1 GW de SOFC', '2024-11', '2024-11-01', true, 'prensa', 'NV'],
  [25, 'Brookfield', 'BE', 'financiamiento', 'financiamiento', 'Hasta 5 mil M USD', '2025-10', '2025-10-01', true, 'prensa', 'NV'],
  [26, 'AMD', 'OPENAI', 'proveedor', 'proveedor/inversión', '6 GW de Instinct; warrant de hasta 160 M acciones', '2025-10-06', '2025-10-06', false, '[61]', 'E'],
  [27, 'AVGO', 'OPENAI', 'proveedor', 'proveedor', '10 GW de aceleradores propios, 2S26-2029', '2025-10-13', '2025-10-13', false, '[62]', 'E'],
  [28, 'NVDA', 'OPENAI', 'proveedor', 'proveedor/inversión', 'Carta de intención ≥10 GW; hasta 100 mil M USD', '2025-09-22', '2025-09-22', false, '[63]', 'E (LOI)'],
  [29, 'ORCL', 'OPENAI', 'nube', 'nube', '4.5 GW Stargate; ~300 mil M USD (WSJ)', '2025-07-22 / 09-10', '2025-07-22', false, '[64]', 'NV'],
  [30, 'MSFT', 'OPENAI', 'nube', 'nube/inversión', 'Compromiso de 250 mil M USD en Azure', '2025-10-28', '2025-10-28', false, 'prensa', 'NV'],
  [31, 'AMZN', 'OPENAI', 'nube', 'nube', '38 mil M USD a 7 años', '2025-11-03', '2025-11-03', false, '[65]', 'NV'],
  [32, 'CRWV', 'OPENAI', 'nube', 'nube', 'Orden adicional de hasta ~6.5 mil M USD', '2025-09-25', '2025-09-25', false, '[66]', 'E'],
  [33, 'CRWV', 'META', 'nube', 'nube', 'Hasta ~14.2 mil M USD a 2031', '2025-09-30', '2025-09-30', false, '[67]', 'E'],
  [34, 'CRWV', 'META', 'nube', 'nube', '~21 mil M USD más a 2032', '2026-04-09', '2026-04-09', false, '[68]', 'E'],
  [35, 'CRWV', 'MSFT', 'cliente', 'cliente', 'MSFT ~62 % de ingresos de CRWV en 2024', '2025', '2025-01-01', true, 'memoria', 'NV'],
  [36, 'NBIS', 'MSFT', 'nube', 'nube', '17.4 mil M USD (hasta 19.4) a 5 años', '2025-09-08', '2025-09-08', false, '[70]', 'E'],
  [37, 'IREN', 'MSFT', 'nube', 'nube', '9.7 mil M USD a 5 años, GB300', '2025-11-03', '2025-11-03', false, '[71]', 'E'],
  [38, 'DELL', 'IREN', 'proveedor', 'proveedor', '~5.8 mil M USD de GPU y equipo', '2025-11-03', '2025-11-03', false, '[71]', 'E'],
  [39, 'WULF', 'Fluidstack', 'arrendamiento', 'arrendamiento/financiamiento', '>200 MW a 10 años; warrants ~8 % para Google (backstop GOOGL)', '2025-08-14', '2025-08-14', false, '[72] †', 'E'],
  [40, 'GOOGL', 'WULF', 'financiamiento', 'financiamiento', 'Backstop adicional 1.4 mil M; ~14 % pro forma', '2025-08-18', '2025-08-18', false, 'EDGAR', 'E'],
  [41, 'CIFR', 'Fluidstack', 'arrendamiento', 'arrendamiento/financiamiento', '168 MW a 10 años; warrants 24.2 M acciones (backstop GOOGL)', '2025-09-25', '2025-09-25', false, '[73b] †', 'E'],
  [42, 'NVDA', 'INTC', 'inversion', 'inversión', '5 mil M USD a 23.28 USD/acción; co-desarrollo x86', '2025-09-18 / cierre 12-29', '2025-09-18', false, '[69]', 'E'],
  [43, 'GOOGL', 'ANTHROPIC', 'nube', 'nube', 'Hasta 1 M de TPU, >1 GW en 2026', '2025-10-23', '2025-10-23', false, '[74b]', 'E'],
  [44, 'AMZN', 'ANTHROPIC', 'inversion', 'inversión/nube', '4 mil M más (8 mil M total)', '2024-11-22', '2024-11-22', false, 'prensa', 'NV'],
  [45, 'MSFT', 'ANTHROPIC', 'inversion', 'inversión/nube', 'MSFT hasta 5 mil M; Anthropic compra 30 mil M de Azure', '2025-11-18', '2025-11-18', false, 'prensa', 'NV'],
  [45, 'NVDA', 'ANTHROPIC', 'inversion', 'inversión/nube', 'NVDA hasta 10 mil M', '2025-11-18', '2025-11-18', false, 'prensa', 'NV'],
  [46, 'NVDA', 'Clientes A/B de NVDA', 'cliente', 'cliente', '22 % y 14 % de ingresos FY26 (sin nombre)', '10-K FY26', '2026-02-25', true, '[76] †', 'E'],
  [47, 'Proveedor X de SMCI', 'SMCI', 'proveedor', 'proveedor', '64.4 % de compras (casi seguro NVDA, sin nombre)', '10-K FY25', '2025-08-28', true, '[77] †', 'E (nombre NV)'],
  [48, 'CRDO', '2 clientes de CRDO', 'cliente', 'cliente', '2 clientes >10 %; top-10 ~90 %', '10-K FY26', '2026-06-25', true, '[78] †', 'E (nombres NV)'],
  [49, 'CLS', '3 clientes de CLS', 'cliente', 'cliente', '32 / 14 / 12 %', '10-K FY25', '2026-01-30', true, '[79]', 'E parcial'],
];
const porTicker = Object.fromEntries(instrumentos.map((i) => [i.ticker, i]));
const ETIQUETA_NODO = { OPENAI: 'OpenAI', ANTHROPIC: 'Anthropic', BEP: 'Brookfield (BEP)' };
const nodos = new Map();
const aristas = A.map(([fila, o, d, tipo, tipoTexto, que, anuncio, fecha, aprox, fuente, etiqueta], i) => {
  for (const id of [o, d]) {
    if (nodos.has(id)) continue;
    const inst = porTicker[id];
    nodos.set(id, {
      id,
      etiqueta: ETIQUETA_NODO[id] ?? id,
      capa: inst?.capa ?? (/clientes|Proveedor X/i.test(id) ? 'ANONIMO' : id === 'BEP' ? 'EXTERNO' : 'NO_COTIZA'),
      anillo: inst?.anillo ?? 'periferia',
      cotiza: Boolean(inst?.precio) || id === 'BEP',
    });
  }
  return { id: `e${i + 1}`, fila, origen: o, destino: d, tipo, tipoTexto, que, anuncio, fecha, fechaAprox: aprox, fuente, etiqueta };
});
escribir('grafo.json', {
  meta: meta('grafo.json', 'Aristas transcritas de docs/investigacion/12-ecosistema-ia.md §C.3 (E = documento oficial; NV = prensa o memoria). Lista curada con sesgo de selección: solo hacia adelante.'),
  nodos: [...nodos.values()],
  aristas,
});

// ---------- posiciones paper + curva vs SPY ----------
const CAPITAL = 10000;
const PESOS = { SPY: 0.18, SMH: 0.14, SOXX: 0.09, GRID: 0.06, XLU: 0.05, NVDA: 0.048, TSM: 0.045, VRT: 0.04, CEG: 0.038, MU: 0.035, ETN: 0.03, ANET: 0.03 };
const ETF_IA = new Set(['SMH', 'SOXX', 'GRID']); // temáticos / semis: cuentan para el tema
const capaRiesgo = (t) => (t === 'SMH' || t === 'SOXX' ? 'ETF_semis' : t === 'GRID' ? 'ETF_red' : t === 'SPY' || t === 'XLU' ? 'ETF_contexto' : porTicker[t].capa);
const enTema = (t) => ETF_IA.has(t) || /^L(0[1-9]|1[0-3])_/.test(porTicker[t]?.capa ?? '');

const INI = SESIONES.length - 120;
let cartera = 100;
let spy = 100;
const curva = [{ t: SESIONES[INI], cartera, spy }];
for (let i = INI + 1; i < SESIONES.length; i++) {
  let rc = 0;
  for (const [t, w] of Object.entries(PESOS)) rc += w * (velasPor[t][i].c / velasPor[t][i - 1].c - 1);
  cartera *= 1 + rc - 0.00002; // costo sintético de rebalanceo
  spy *= velasPor.SPY[i].c / velasPor.SPY[i - 1].c;
  curva.push({ t: SESIONES[i], cartera: r2(cartera), spy: r2(spy) });
}
const capitalHoy = (CAPITAL * cartera) / 100;
let pnlDia = 0;
let pnlTotal = 0;
const posiciones = Object.entries(PESOS).map(([t, w]) => {
  const v = velasPor[t];
  const precio = v.at(-1).c;
  const costo = v[INI].c;
  const cantidad = r4((w * CAPITAL) / costo);
  const valor = r2(cantidad * precio);
  const pd = r2(cantidad * (precio - v.at(-2).c));
  const pt = r2(cantidad * (precio - costo));
  pnlDia += pd;
  pnlTotal += pt;
  return { ticker: t, capa: capaRiesgo(t), cantidad, costoPromedio: costo, precio, valor, peso: 0, pnlDia: pd, pnlTotal: pt };
});
const invertido = posiciones.reduce((s, p) => s + p.valor, 0);
const efectivo = r2(CAPITAL * (1 - Object.values(PESOS).reduce((a, b) => a + b, 0)));
const capitalTotal = r2(invertido + efectivo);
for (const p of posiciones) p.peso = r4(p.valor / capitalTotal);
void capitalHoy;
escribir('posiciones.json', {
  meta: meta('posiciones.json', 'Cartera PAPER SIMULADA (no hay paper corriendo todavía; rebanada 4 de FUNCIONAL §7). Capital ficticio de 10,000 USD.'),
  modo: 'paper',
  broker: 'SimBroker (simulado)',
  capitalUsd: capitalTotal,
  efectivoUsd: efectivo,
  pnlDiaUsd: r2(pnlDia),
  pnlTotalUsd: r2(pnlTotal),
  posiciones,
  curva,
});

// ---------- riesgo ----------
const pesoTema = posiciones.filter((p) => enTema(p.ticker)).reduce((s, p) => s + p.peso, 0);
const porCapa = {};
for (const p of posiciones) porCapa[p.capa] = (porCapa[p.capa] ?? 0) + p.peso;
const capas = Object.entries(porCapa)
  .filter(([c]) => c !== 'ETF_contexto')
  .map(([nombre, peso]) => ({ nombre, peso: r4(peso), tope: 0.25 }))
  .sort((a, b) => b.peso - a.peso);
let pico = 0;
let dd = 0;
for (const p of curva) {
  pico = Math.max(pico, p.cartera);
  dd = Math.min(dd, p.cartera / pico - 1);
}
const ddActual = curva.at(-1).cartera / pico - 1;
// correlación 60 sesiones cartera vs SMH
const rets = (arr) => arr.slice(1).map((x, i) => x / arr[i] - 1);
const rc60 = rets(curva.slice(-61).map((p) => p.cartera));
const rs60 = rets(velasPor.SMH.slice(-61).map((v) => v.c));
const media = (a) => a.reduce((s, x) => s + x, 0) / a.length;
const corr = (a, b) => {
  const ma = media(a), mb = media(b);
  let num = 0, da = 0, db = 0;
  a.forEach((x, i) => { num += (x - ma) * (b[i] - mb); da += (x - ma) ** 2; db += (b[i] - mb) ** 2; });
  return num / Math.sqrt(da * db);
};
const ultimo = curva.at(-1);
const penultimo = curva.at(-2);
escribir('riesgo.json', {
  meta: meta('riesgo.json', 'Estado de riesgo SIMULADO, calculado sobre la cartera paper simulada. Topes = valores iniciales de ARQUITECTURA-NUBE §7.1 (parámetros versionados en src/eslabon/riesgo/parametros.py).'),
  topes: { temaIa: 0.6, temaIaConInterruptor: 0.3, capa: 0.25, posicionEtf: 0.2, posicionAccion: 0.05, perdidaDiaria: 0.02, drawdownPausa: 0.1, drawdownFin: 0.15 },
  tema: { nombre: 'cadena IA (L01-L13 + ETFs temáticos/semis)', peso: r4(pesoTema), tope: 0.6 },
  capas,
  perdidaDiaPct: r4(ultimo.cartera / penultimo.cartera - 1),
  drawdownPct: r4(ddActual),
  drawdownMaxPct: r4(dd),
  correlacionVsSmh: r2(corr(rc60, rs60)),
  interruptorBurbuja: {
    activo: false,
    retornoSmh2a: 0.87,
    umbral: 1.0,
    nota: 'H-IA5 (Greenwood-Shleifer-You 2019): si SMH > +100 % en 2 años el tope por tema baja de 60 % a 30 %. Valor SIMULADO; en real sale de gold con 504 sesiones.',
  },
  killSwitch: { activo: false, desde: null, motivo: null, cambiadoPor: null },
  eventos: [
    { momento: '2026-10-21T22:50:03-04:00', tipo: 'recorte', detalle: 'SMH: tope por capa ETF_semis (25 %): 18.00% -> 16.00%' },
    { momento: '2026-10-21T22:50:03-04:00', tipo: 'recorte', detalle: 'NVDA: tope por posición (acción individual 5 %): 7.00% -> 5.00%' },
    { momento: '2026-10-21T22:50:03-04:00', tipo: 'recorte', detalle: 'VRT: tope por tema cadena IA (60 %): 5.50% -> 4.40%' },
    { momento: '2026-10-21T22:50:03-04:00', tipo: 'rechazo', detalle: 'AMD: la correlación realizada 60 d del portafolio vs SMH subiría a 0.87 (> 0.85)' },
    { momento: '2026-10-21T22:50:03-04:00', tipo: 'rechazo', detalle: 'AAOI: datos frescos: la última barra tiene 2 sesiones de antigüedad' },
    { momento: '2026-10-21T16:31:12-04:00', tipo: 'datos', detalle: 'Calidad de barras del día: OK (184/184 tickers, 0 huecos)' },
    { momento: '2026-10-20T22:50:01-04:00', tipo: 'recorte', detalle: 'SOXX: tope por capa ETF_semis (25 %): 11.00% -> 9.00%' },
    { momento: '2026-10-19T22:50:02-04:00', tipo: 'interruptor', detalle: 'H-IA5 evaluado: SMH +87 % en 2 años < umbral 100 %; interruptor apagado' },
    { momento: '2026-10-15T10:02:44-04:00', tipo: 'kill_switch', detalle: 'Kill switch desactivado por Kike tras prueba de simulacro (activo 6 min)' },
  ],
});

// ---------- señales y decisiones ----------
const D = (id, momento, hipotesis, ticker, accion, obj, fin, resultado, porque, motivos = []) => ({
  id, momento, hipotesis, ticker, capa: porTicker[ticker]?.capa ?? '-', accion, pesoObjetivo: obj, pesoFinal: fin, resultado, porque, motivosRiesgo: motivos,
});
const M1 = '2026-10-21T22:45:00-04:00';
const M0 = '2026-10-20T22:45:00-04:00';
escribir('senales.json', {
  meta: meta('senales.json', 'Decisiones SIMULADAS del escenario A (decisión 22:45 ET, gestor 22:50 ET). Ninguna orden se envió: hoy no hay paper corriendo.'),
  decisiones: [
    D('d-1021-01', M1, 'TREND-MA', 'SMH', 'subir', 0.18, 0.16, 'recortada', 'Tendencia 200 d positiva y momento 12-1 en el tercil alto.', ['tope por capa ETF_semis (25 %): 18.00% -> 16.00%']),
    D('d-1021-02', M1, 'TREND-MA', 'NVDA', 'subir', 0.07, 0.05, 'recortada', 'Momento 12-1 alto; señal de tendencia vigente.', ['tope por posición (acción individual 5 %): 7.00% -> 5.00%']),
    D('d-1021-03', M1, 'TREND-MA', 'VRT', 'subir', 0.055, 0.044, 'recortada', 'Cruce de media 50/200 al alza.', ['tope por tema cadena IA (60 %): 5.50% -> 4.40%']),
    D('d-1021-04', M1, 'TREND-MA', 'AMD', 'subir', 0.04, 0, 'rechazada', 'Ruptura de máximo de 52 semanas.', ['correlación realizada 60 d del portafolio vs SMH subiría a 0.87 (> 0.85)']),
    D('d-1021-05', M1, 'TREND-MA', 'AAOI', 'subir', 0.02, 0, 'rechazada', 'Momento extremo de corto plazo.', ['datos frescos: la última barra tiene 2 sesiones de antigüedad', 'AAOI es P1 sin SIC: requiere revisión fiscal']),
    D('d-1021-06', M1, 'TREND-MA', 'SPY', 'mantener', 0.18, 0.18, 'aprobada', 'Núcleo del esquema núcleo-satélite; sin cambio.'),
    D('d-1021-07', M1, 'TREND-MA', 'CEG', 'bajar', 0.038, 0.03, 'aprobada', 'Tendencia 50 d se debilita.'),
    D('d-1021-08', M1, 'TREND-MA', 'XLU', 'mantener', 0.05, 0.05, 'aprobada', 'Control defensivo; sin cambio.'),
    D('d-1020-01', M0, 'TREND-MA', 'SOXX', 'subir', 0.11, 0.09, 'recortada', 'Tendencia positiva en semis de peso más repartido.', ['tope por capa ETF_semis (25 %): 11.00% -> 9.00%']),
    D('d-1020-02', M0, 'TREND-MA', 'GRID', 'subir', 0.06, 0.06, 'aprobada', 'Tendencia 200 d positiva en red eléctrica.'),
    D('d-1020-03', M0, 'TREND-MA', 'MU', 'mantener', 0.035, 0.035, 'aprobada', 'Sin cambio de señal.'),
  ],
});

// ---------- laboratorio ----------
escribir('laboratorio.json', {
  meta: meta('laboratorio.json', 'Registro de experimentos SIMULADO: hipótesis reales de FUNCIONAL §6 y PLAN, cifras inventadas para la UI. Veredictos = propuestas; solo Kike cierra una familia.'),
  familiasAbiertasAnio: 3,
  presupuestoFamiliasAnio: 12,
  hipotesis: [
    { id: 'TREND-MA', familia: 'trend multi-activo', enunciado: 'Trend de ETFs multi-activo con costos supera a SPY ajustado por riesgo fuera de muestra.', escenario: 'A', estado: 'validacion', veredicto: 'iterar', intentos: 14, sharpeObservado: 0.71, observaciones: 2520, dsr: 0.62, pbo: 0.31, conSesgoSeleccion: false, nota: 'Rebanada 1. Sharpe neto de costos; walk-forward 2016-2026.' },
    { id: 'H-ID1', familia: 'intradía última media hora', enunciado: 'El retorno 9:30-15:30 predice la última media hora de SPY/QQQ (acciones enteras, salida CLS 15:45).', escenario: 'B', estado: 'backtest', veredicto: 'sin veredicto', intentos: 6, sharpeObservado: 0.38, observaciones: 2500, dsr: 0.21, pbo: 0.48, conSesgoSeleccion: false, nota: 'Kill-test de B (rebanada 2): muere si t < 3 neto.' },
    { id: 'H-IA5', familia: 'interruptor de burbuja', enunciado: 'Reducir exposición a semis tras > 100 % en 2 años mejora máxima caída y Sharpe.', escenario: 'transversal', estado: 'backtest', veredicto: 'sin veredicto', intentos: 3, sharpeObservado: 0.44, observaciones: 6300, dsr: 0.55, pbo: null, conSesgoSeleccion: false, nota: 'Filtro de riesgo vivo desde el día 1 con parámetros de la literatura.' },
    { id: 'H-IA1', familia: 'venta mensual TSMC', enunciado: 'La aceleración de la venta mensual de TSMC (6-K) predice el CAR +1…+5 de TSM y L4/L1.', escenario: 'A', estado: 'pre-registro', veredicto: 'sin veredicto', intentos: 0, sharpeObservado: null, observaciones: 0, dsr: null, pbo: null, conSesgoSeleccion: false, nota: '≈ 320 eventos desde 1999. Pre-registro antes de tocar datos.' },
    { id: 'H-REG', familia: 'régimen era IA', enunciado: 'Modelo entrenado 2023-2026 supera al de 2010-2026 en ≥ 3 de 5 métricas con Bonferroni.', escenario: 'transversal', estado: 'pendiente', veredicto: 'sin veredicto', intentos: 0, sharpeObservado: null, observaciones: 0, dsr: null, pbo: null, conSesgoSeleccion: false, nota: 'Acompaña a todas las familias (FUNCIONAL §6.3).' },
    { id: 'H-IA3', familia: 'líder → seguidores', enunciado: 'El retorno de NVDA/TSM en t predice t+1…t+5 de nodos chicos con arista vigente.', escenario: 'A', estado: 'pendiente', veredicto: 'sin veredicto', intentos: 0, sharpeObservado: null, observaciones: 0, dsr: null, pbo: null, conSesgoSeleccion: true, nota: 'Solo hacia adelante (paper): universo curado con sesgo de selección.' },
    { id: 'ROT-SECT', familia: 'rotación sectorial', enunciado: 'Rotación mensual entre ETFs sectoriales por momento relativo.', escenario: 'A', estado: 'archivada', veredicto: 'archivar', intentos: 9, sharpeObservado: 0.29, observaciones: 2520, dsr: 0.08, pbo: 0.71, conSesgoSeleccion: false, nota: 'Ejemplo de archivada: no supera el Sharpe mínimo por suerte.' },
  ],
});

// ---------- datos y operación ----------
escribir('operacion.json', {
  meta: meta('operacion.json', 'Salud de pipelines y gasto SIMULADOS. En real: Step Functions, tabla ops y Cost Explorer (etiqueta proyecto=eslabon).'),
  pipelines: [
    { id: 'taiwan', nombre: 'Archivador de Taiwán (OpenAPI TWSE/MOPS)', horario: 'diario 19:00 CDMX', estado: 'ok', ultimaIngesta: '2026-10-21T19:00:41-06:00', filas: 1874, calidad: 'manifiesto OK, hash verificado', destino: 's3://eslabon-bronze-881953411486/taiwan/' },
    { id: 'barras', nombre: 'Barras diarias (Tiingo)', horario: 'diario 16:30 ET', estado: 'pendiente', ultimaIngesta: null, filas: null, calidad: 'espera llave de Tiingo', destino: 'bronze/barras_diarias/' },
    { id: 'holdings', nombre: 'Holdings diarios de ETFs (SMH, SOXX, XSD, GRID, XLU, IGV)', horario: 'diario 20:00 ET', estado: 'pendiente', ultimaIngesta: null, filas: null, calidad: 'etapa 1', destino: 'bronze/holdings_etf/' },
    { id: 'edgar', nombre: 'SEC EDGAR (8-K, 6-K, Form 4)', horario: 'diario 22:00 ET', estado: 'pendiente', ultimaIngesta: null, filas: null, calidad: 'espera correo para User-Agent (P-08)', destino: 'bronze/edgar/' },
    { id: 'calidad', nombre: 'Validación de calidad de barras', horario: 'diario 16:45 ET', estado: 'ok', ultimaIngesta: '2026-10-21T16:31:12-04:00', filas: 184, calidad: '184/184 tickers, 0 huecos (SIMULADO)', destino: 'ops/calidad' },
    { id: 'decision', nombre: 'Motor de decisión A + gestor de riesgo', horario: 'diario 22:45 ET', estado: 'ok', ultimaIngesta: '2026-10-21T22:50:03-04:00', filas: 12, calidad: '3 recortes, 2 rechazos', destino: 'DynamoDB estado vivo' },
    { id: 'intradia', nombre: 'Captura intradía (Fargate 09:15-16:15 ET)', horario: 'sesión', estado: 'pendiente', ultimaIngesta: null, filas: null, calidad: 'solo si B sobrevive el kill-test', destino: 'DynamoDB + bronze' },
    { id: 'tutor', nombre: 'Extracción de conocimiento (LLM batch)', horario: 'nocturno', estado: 'retrasado', ultimaIngesta: '2026-10-19T23:40:00-04:00', filas: 37, calidad: 'cola atrasada 2 días (SIMULADO)', destino: 'kn_documents' },
  ],
  gasto: {
    mes: '2026-10',
    acumuladoUsd: 3.42,
    pronosticoUsd: 5.1,
    topeUsd: 50,
    alertas: [0.5, 0.8, 1.0],
    frenoAl: 1.2,
    porServicio: [
      { servicio: 'S3 (bronze + Object Lock)', usd: 1.18 },
      { servicio: 'Lambda', usd: 0.21 },
      { servicio: 'CloudWatch Logs', usd: 0.64 },
      { servicio: 'DynamoDB', usd: 0.12 },
      { servicio: 'KMS / Secrets / SSM', usd: 1.04 },
      { servicio: 'Otros', usd: 0.23 },
    ],
  },
});

// ---------- conocimiento ----------
const docs = aristas.map((a) => {
  const fuenteTipo = a.etiqueta.startsWith('E') ? (/10-K/.test(a.anuncio) ? '10-K' : /OPENAI|ANTHROPIC/.test(a.destino) && a.fuente === 'prensa' ? 'prensa' : '8-K / comunicado') : a.fuente === 'memoria' ? 'memoria (sin documento)' : 'prensa';
  return {
    id: `doc-${a.id}`,
    tipo: fuenteTipo,
    tickers: [a.origen, a.destino].filter((x) => porTicker[x]),
    titulo: `${nodos.get(a.origen).etiqueta} → ${nodos.get(a.destino).etiqueta}: ${a.tipoTexto}`,
    resumen: a.que,
    ocurrio: a.fecha,
    publicado: isoEt(a.fecha, '16:30:00'),
    ingerido: isoEt(a.fecha, '22:00:00'),
    fuente: `investigacion/12 §C.3 fila ${a.fila} ${a.fuente}${a.fechaAprox ? ' (fecha aproximada)' : ''}`,
    etiqueta: a.etiqueta.startsWith('E') ? 'EVIDENCIA' : 'NO VERIFICADO',
  };
});
const rndDoc = mulberry32(hash('tsmc'));
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre'];
MESES.forEach((m, i) => {
  const mes = String(i + 2).padStart(2, '0');
  const crec = r2(25 + 20 * rndDoc());
  docs.push({
    id: `doc-tsmc-2026-${String(i + 1).padStart(2, '0')}`,
    tipo: '6-K (venta mensual)',
    tickers: ['TSM'],
    titulo: `TSMC publica la venta de ${m} 2026`,
    resumen: `Venta mensual de ${m}: +${crec} % a/a (CIFRA SIMULADA). Evento ancla de H-IA1.`,
    ocurrio: `2026-${mes}-10`,
    publicado: isoEt(`2026-${mes}-10`, '05:30:00'),
    ingerido: isoEt(`2026-${mes}-10`, '06:00:00'),
    fuente: 'SIMULADO (en real: 6-K en EDGAR con acceptanceDateTime)',
    etiqueta: 'SIMULADO',
  });
});
docs.push({
  id: 'doc-spcx-ipo', tipo: 'prensa', tickers: ['SPCX'], titulo: 'SpaceX empieza a cotizar como SPCX',
  resumen: 'Debut en bolsa; entra a la periferia lateral (se observa, no se opera).', ocurrio: '2026-06-12',
  publicado: '2026-06-12T09:30:00-04:00', ingerido: '2026-06-12T22:00:00-04:00', fuente: 'CLAUDE.md regla 5 (texto SIMULADO)', etiqueta: 'SIMULADO',
});
escribir('conocimiento.json', {
  meta: meta('conocimiento.json', 'Documentos: las aristas de investigacion/12 §C.3 (resumen real, hora de publicación SIMULADA a las 16:30 ET) + eventos sintéticos de TSMC. En real: S3 Vectors + kn_* con published_at.'),
  documentos: docs,
});

console.log(`Mocks escritos en ${SALIDA}: ${instrumentos.length} instrumentos, ${Object.keys(velasPor).length} series de velas, ${aristas.length} aristas, ${docs.length} documentos.`);
