// Datos "reales" ficticios en memoria (forma de scripts/front/exportar.py) para pruebas de UI con ClienteArchivos.
import { ClienteArchivos } from '../datos/clienteArchivos';
import { ClienteSimulado, type LectorJson } from '../datos/clienteSimulado';
import type { MetaExportacion, Universo } from '../datos/tipos';
import { almacenMemoria, lectorDisco } from './utiles';

export const CORTE = '2026-10-23';
const TICKERS: [string, string, 'nucleo' | 'contexto'][] = [
  ['SPY', 'ETF', 'contexto'], ['SMH', 'ETF', 'contexto'], ['NVDA', 'L02_diseno', 'nucleo'], ['MU', 'L03_memoria', 'nucleo'],
];
const metaReal = (origen: string) => ({ simulado: false, generado: '2026-10-24T19:00:00-06:00', origen, nota: 'cierre diario' });

function fechas(n: number): string[] {
  const salida: string[] = [];
  const d = new Date(Date.UTC(2026, 9, 23));
  while (salida.length < n) {
    if (d.getUTCDay() % 6 !== 0) salida.unshift(d.toISOString().slice(0, 10));
    d.setUTCDate(d.getUTCDate() - 1);
  }
  return salida;
}
const F = fechas(300);
const velas = (base: number) => F.map((t, i) => ({ t, o: base + i, h: base + i + 1, l: base + i - 1, c: base + i + 0.5, v: 1000 + i }));

/** Precio de cierre de cada ticker en el universo ficticio (SPY 399.5, SMH 499.5, NVDA 599.5, MU 699.5). */
export const CIERRE: Record<string, number> = Object.fromEntries(TICKERS.map(([t], k) => [t, 100 * (k + 1) + 299.5]));

const META: MetaExportacion = {
  version: 1, fechaCorte: CORTE, exportado: '2026-10-24T19:00:00-06:00', tipo: 'cierre_diario', nota: 'cierre',
  ventana: { desde: F[0], hasta: CORTE, sesiones: F.length, anios: 3 }, tickers: { universo: 4, conVelas: 4 },
  fuentes: [{ tabla: 'eslabon.barras_diarias', fuente: 'x', uso: 'OHLCV' }],
  cuadres: {
    estado: 'ok', criticos: [], avisos: [],
    cruceFuentes: { sesion: CORTE, filas: 4, coincidenPct: 100, tolerancia: '0.5 %', difMaxPct: 0, difMaxTicker: 'SPY', estado: 'ok' },
    tickersUltimaSesion: { esperados: 4, conDato: 4, faltan: [], estado: 'ok' },
    barrasDudosas: { enSilver: 5, exportadas: [], estado: 'ok' },
  },
  archivos: [],
};

export function datosFicticios(): Record<string, unknown> {
  const universo: Universo = {
    meta: metaReal('datos/universo.json'), sesion: CORTE, unidadPrecio: 'usd',
    instrumentos: TICKERS.map(([ticker, capa, anillo]) => ({
      ticker, nombre: ticker, capa, anillo, prioridad: 'P0', sicMx: 'Si', liquidez: '>1000M', nota: '',
      precio: CIERRE[ticker], variacionPct: 0.25, rol: anillo === 'nucleo' ? 'operable' : 'control',
      etfReferencia: capa === 'ETF' ? 'SPY' : 'SMH', variaciones: { '1d': 0.25, '1s': 1, '1m': 3, '3m': 9, '12m': 40 }, ultimaSesion: CORTE,
    })),
  };
  const d: Record<string, unknown> = {
    'meta.json': META,
    'universo.json': universo,
    'capas.json': { meta: metaReal('datos/capas.json'), fechas: F, capas: [{ id: 'L02_diseno', n: 1, etf: 'SMH', serie: F.map((_, i) => 100 + i) }, { id: 'L03_memoria', n: 1, etf: 'SMH', serie: F.map((_, i) => 100 - i / 10) }] },
    'macro.json': { meta: metaReal('datos/macro.json'), series: [{ id: 'DGS10', nombre: 'Tesoro 10 años', unidad: '%', valor: 5.13, fecha: '2026-10-21', previo: 5.12, fechaPrevio: '2026-10-20' }] },
  };
  TICKERS.forEach(([t], k) => (d[`velas/${t}.json`] = { meta: metaReal(`datos/velas/${t}.json`), ticker: t, unidad: 'usd', velas: velas(100 * (k + 1)) }));
  return d;
}

const lectorMemoria = (d: Record<string, unknown>): LectorJson => async (ruta) => {
  if (!(ruta in d)) throw new Error(`HTTP 404 ${ruta}`);
  return structuredClone(d[ruta]);
};

export const clienteReal = () => new ClienteArchivos(lectorMemoria(datosFicticios()), new ClienteSimulado(lectorDisco, almacenMemoria()));
