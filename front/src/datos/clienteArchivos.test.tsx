// ClienteArchivos: precios reales al cierre desde public/datos/ (fixtures en memoria; los datos reales no van a git),
// delegación marcada como SIMULADO, caída al simulado con aviso y etiquetas real/simulado visibles en la UI.
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

function comodin(): any {
  const f: any = new Proxy(() => f, {
    get: (_t, p) => (p === Symbol.toPrimitive ? () => 0 : p === 'then' ? undefined : p === 'nonempty' || p === 'empty' ? () => false : f),
    apply: () => f,
  });
  return f;
}
vi.mock('lightweight-charts', () => ({
  createChart: () => comodin(),
  createSeriesMarkers: () => comodin(),
  createTextWatermark: () => comodin(),
  CandlestickSeries: {}, LineSeries: {}, HistogramSeries: {}, ColorType: { Solid: 'solid' }, CrosshairMode: { Normal: 0 }, LineStyle: { Dashed: 2, Dotted: 1 },
}));
vi.mock('cytoscape', () => ({ default: () => comodin() }));

import App from '../App';
import { ProveedorEslabon } from '../contexto';
import { debeRecargar } from '../componentes/EstadoDatos';
import { almacenMemoria, lectorDisco } from '../pruebas/utiles';
import { ClienteArchivos, FormaInvalida, marcarSimulado } from './clienteArchivos';
import { ClienteSimulado, type LectorJson } from './clienteSimulado';
import { AVISO_SIN_DATOS, crearCliente, resolverCliente } from './index';
import type { MetaExportacion, Universo } from './tipos';

afterEach(cleanup);

const CORTE = '2026-10-23';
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

function datosFicticios(meta: MetaExportacion = META): Record<string, unknown> {
  const universo: Universo = {
    meta: metaReal('datos/universo.json'), sesion: CORTE, unidadPrecio: 'usd',
    instrumentos: TICKERS.map(([ticker, capa, anillo], k) => ({
      ticker, nombre: ticker, capa, anillo, prioridad: 'P0', sicMx: 'Si', liquidez: '>1000M', nota: '',
      precio: 100 * (k + 1) + 299.5, variacionPct: 0.25, rol: anillo === 'nucleo' ? 'operable' : 'control',
      etfReferencia: capa === 'ETF' ? 'SPY' : 'SMH', variaciones: { '1d': 0.25, '1s': 1, '1m': 3, '3m': 9, '12m': 40 }, ultimaSesion: CORTE,
    })),
  };
  const d: Record<string, unknown> = {
    'meta.json': meta,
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
const lectorRoto: LectorJson = async (ruta) => {
  throw new Error(`HTTP 404 ${ruta}`);
};
const simulado = () => new ClienteSimulado(lectorDisco, almacenMemoria());
const archivos = (d = datosFicticios()) => new ClienteArchivos(lectorMemoria(d), simulado());

describe('ClienteArchivos: forma de los datos reales', () => {
  it('lee universo, velas, capas, macro y meta con la forma de tipos.ts y marcados como reales', async () => {
    const c = archivos();
    expect(c.fuente).toBe('archivos');
    const u = await c.universo();
    expect(u.meta.simulado).toBe(false);
    expect(u.unidadPrecio).toBe('usd');
    expect(u.instrumentos.map((i) => i.ticker)).toEqual(['SPY', 'SMH', 'NVDA', 'MU']);
    expect(u.instrumentos[2].variaciones?.['12m']).toBe(40);
    const v = await c.velas('NVDA');
    expect(v.unidad).toBe('usd');
    expect(v.velas.at(-1)).toMatchObject({ t: CORTE });
    expect(Object.keys(v.velas[0]).sort()).toEqual(['c', 'h', 'l', 'o', 't', 'v']);
    const capas = await c.capas();
    expect(capas.capas.every((x) => x.serie.length === capas.fechas.length)).toBe(true);
    expect((await c.macro()).series[0].id).toBe('DGS10');
    expect((await c.exportacion()).fechaCorte).toBe(CORTE);
  });

  it('rechaza archivos que no se declaran reales o con forma rota, y tickers inválidos', async () => {
    const d = datosFicticios();
    (d['universo.json'] as Universo).meta.simulado = true;
    await expect(archivos(d).universo()).rejects.toBeInstanceOf(FormaInvalida);
    const d2 = datosFicticios();
    delete (d2['velas/NVDA.json'] as Record<string, unknown>).velas;
    await expect(archivos(d2).velas('NVDA')).rejects.toBeInstanceOf(FormaInvalida);
    await expect(archivos().velas('../x')).rejects.toThrow(/inválido/);
    await expect(archivos().velas('TSM')).rejects.toThrow(/404/); // fuera del universo exportado
  });

  it('meta.json se relee sin caché (para detectar una exportación nueva)', async () => {
    const d = datosFicticios();
    const c = archivos(d);
    expect((await c.exportacion()).fechaCorte).toBe(CORTE);
    d['meta.json'] = { ...META, fechaCorte: '2026-10-26' };
    expect((await c.exportacion()).fechaCorte).toBe('2026-10-26');
    expect(debeRecargar(CORTE, '2026-10-26')).toBe(true);
    expect(debeRecargar(null, CORTE)).toBe(false);
    expect(debeRecargar(CORTE, CORTE)).toBe(false);
  });
});

describe('ClienteArchivos: lo que aún no es real sale marcado como SIMULADO', () => {
  it('señales, posiciones, riesgo, laboratorio, grafo, eventos, operación y conocimiento traen meta.simulado = true', async () => {
    const c = archivos();
    const metas = await Promise.all([
      c.senales(), c.posiciones(), c.riesgo(), c.laboratorio(), c.grafo(), c.eventos(), c.operacion(),
      c.buscarConocimiento({ texto: 'NVDA', fecha: CORTE }),
    ]);
    for (const m of metas) {
      expect(m.meta.simulado).toBe(true);
      expect(m.meta.nota).toMatch(/Sin datos reales todavía/);
    }
  });

  it('marcarSimulado nunca convierte un dato en real y conserva el resto', () => {
    const x = marcarSimulado({ meta: { simulado: false, generado: 'g', origen: 'o' }, valor: 3 });
    expect(x.meta.simulado).toBe(true);
    expect(x.valor).toBe(3);
  });

  it('el kill switch sigue siendo el estado simulado del navegador', async () => {
    const c = archivos();
    const e = await c.cambiarKillSwitch(true, 'prueba');
    expect(e.cambiadoPor).toMatch(/SIMULADO/);
    await expect(c.cambiarKillSwitch(true, ' ')).rejects.toThrow(/motivo/);
  });
});

describe('Elección del cliente y caída al simulado', () => {
  it('VITE_FUENTE=archivos crea ClienteArchivos; simulado y api se respetan', async () => {
    expect(crearCliente({ VITE_FUENTE: 'archivos' })).toBeInstanceOf(ClienteArchivos);
    expect((await resolverCliente({ VITE_FUENTE: 'simulado' }, lectorMemoria(datosFicticios()))).fuente).toBe('simulado');
  });

  it('por defecto usa los datos reales si existe meta.json', async () => {
    const c = await resolverCliente({}, lectorMemoria(datosFicticios()));
    expect(c.fuente).toBe('archivos');
    expect(c.aviso).toBeUndefined();
  });

  it('sin meta.json cae a ClienteSimulado con aviso visible', async () => {
    for (const env of [{}, { VITE_FUENTE: 'archivos' }]) {
      const c = await resolverCliente(env, lectorRoto);
      expect(c.fuente).toBe('simulado');
      expect(c.aviso).toBe(AVISO_SIN_DATOS);
    }
  });

  it('la caída al simulado se ve en el banner', async () => {
    history.replaceState(null, '', '#mercado');
    const c = new ClienteSimulado(lectorDisco, almacenMemoria(), AVISO_SIN_DATOS);
    render(<ProveedorEslabon cliente={c}><App /></ProveedorEslabon>);
    const banner = screen.getByRole('status');
    expect(banner.textContent).toMatch(/DATOS SIMULADOS · paper · sin dinero real/);
    expect(banner.textContent).toMatch(/exportar\.py/);
  });
});

describe('UI con datos reales: cada panel dice si es real o simulado', () => {
  it('el muro dice "al cierre", la fecha de corte y etiqueta real/simulado por panel', async () => {
    localStorage.clear();
    history.replaceState(null, '', '#muro/NVDA');
    render(<ProveedorEslabon cliente={archivos()}><App /></ProveedorEslabon>);
    await screen.findByLabelText('Aula guía', {}, { timeout: 6000 });
    await waitFor(() => expect(screen.getAllByText(`datos al ${CORTE} (cierre)`).length).toBeGreaterThan(0), { timeout: 6000 });
    await waitFor(() => expect(document.querySelectorAll('.cargando').length).toBe(0), { timeout: 6000 });
    expect(document.querySelector('.error')).toBeNull();
    const banner = screen.getByRole('status').textContent ?? '';
    expect(banner).toMatch(new RegExp(`PRECIOS REALES AL CIERRE DEL ${CORTE}`));
    expect(banner).toMatch(/no es tiempo real/);
    expect(banner).toMatch(/SIMULADOS/);
    expect(document.body.textContent).not.toMatch(/en vivo/i);
    // Etiqueta por panel: mapa, vigilancia, gráfica y ficha reales; riesgo, grafo y eventos simulados.
    const etiquetaDe = (titulo: RegExp) => {
      const caja = [...document.querySelectorAll('section.caja')].find((s) => titulo.test(s.querySelector('header .tit')?.textContent ?? ''));
      return caja?.querySelector('header .extra')?.textContent ?? '';
    };
    await waitFor(() => expect(etiquetaDe(/^Riesgo$/)).toMatch(/SIMULADO/));
    expect(etiquetaDe(/Mapa de calor/)).toMatch(/real/);
    expect(etiquetaDe(/^Vigilancia$/)).toMatch(/real/);
    expect(etiquetaDe(/gráfica rica/)).toMatch(/real/);
    expect(etiquetaDe(/^Ficha$/)).toMatch(/real/);
    expect(etiquetaDe(/Grafo/)).toMatch(/SIMULADO/);
    expect(etiquetaDe(/Qué movió hoy/)).toMatch(/SIMULADO/);
    // Horizontes del mapa de calor (solo con datos reales) y macro vigente.
    expect(screen.getByRole('group', { name: 'Horizonte de la variación' })).toBeTruthy();
    expect(screen.getByText('DGS10')).toBeTruthy();
    // Las señales simuladas no se pintan sobre precios reales.
    expect(screen.getAllByText(/sin señales reales/).length).toBeGreaterThan(0);
  }, 30000);

  it('en las vistas normales las simuladas dicen SIMULADO y las de precios dicen real', async () => {
    history.replaceState(null, '', '#mercado');
    render(<ProveedorEslabon cliente={archivos()}><App /></ProveedorEslabon>);
    await waitFor(() => expect(document.querySelector('main h1')?.textContent).toBe('Mercado'));
    await waitFor(() => expect(document.querySelector('main .titulo-vista')?.textContent).toMatch(/real/));
    expect(document.querySelector('main .titulo-vista')?.textContent).toMatch(/al cierre del 2026-10-23/);
    cleanup();
    history.replaceState(null, '', '#senales');
    render(<ProveedorEslabon cliente={archivos()}><App /></ProveedorEslabon>);
    await waitFor(() => expect(document.querySelector('main .titulo-vista')?.textContent).toMatch(/SIMULADO/));
  });
});
