// ClienteVivo (relay local IEX, D-033): sin relay o con el mercado cerrado el tablero es IDÉNTICO al de cierre; con
// relay y mercado abierto se superpone precio y % del día con etiqueta visible; nada simulado se mezcla; sin órdenes.
import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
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
import type { ClienteEslabon } from '../datos';
import { ClienteSimulado } from '../datos/clienteSimulado';
import { CIERRE, CORTE, clienteReal } from '../pruebas/fixturesReales';
import { almacenMemoria, lectorDisco } from '../pruebas/utiles';
import { ClienteVivo, ETIQUETA_VIVO, VACIO, validarSesion, type SocketVivo } from './clienteVivo';
import { datoVivo, ProveedorVivo, velaVivo } from './contextoVivo';

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const TOKEN = 'tok-'.padEnd(43, 'x');
const SESION = { url: 'ws://127.0.0.1:8765/', token: TOKEN };
const HOY = '2026-10-26';

class SocketFalso implements SocketVivo {
  readyState = 0;
  enviados: string[] = [];
  cerrado = false;
  onopen: ((ev: unknown) => void) | null = null;
  onmessage: ((ev: { data: unknown }) => void) | null = null;
  onclose: ((ev: unknown) => void) | null = null;
  onerror: ((ev: unknown) => void) | null = null;
  constructor(public url: string) {}
  send(d: string) {
    this.enviados.push(d);
  }
  close() {
    this.cerrado = true;
  }
  abrir() {
    this.readyState = 1;
    this.onopen?.({});
  }
  llega(m: unknown) {
    this.onmessage?.({ data: JSON.stringify(m) });
  }
}

function vivoFalso(sesion: typeof SESION | null = SESION) {
  const sockets: SocketFalso[] = [];
  const cliente = new ClienteVivo({
    obtenerSesion: async () => sesion,
    crearSocket: (url) => {
      const s = new SocketFalso(url);
      sockets.push(s);
      return s;
    },
    msReintento: 50,
  });
  return { cliente, sockets };
}

const meta = (abierto = true, modo: 'iex' | 'prueba' = 'iex') => ({
  modo, abierto, conectado: true, mensajesPorSeg: 3.2, mensajes: 120, ultimoMensaje: `${HOY}T15:31:02Z`, ultimoSnapshot: null,
  reconexiones: 0, simbolosStream: 30, simbolosRest: 42,
});
const precio = (p: number, dia = HOY, t = `${HOY}T15:31:02Z`) => ({ p, t, dia, o: p - 2, h: p + 1, l: p - 3, origen: 'ws' });

async function montar(cliente: ClienteEslabon, vivo: ClienteVivo | null, hash = '#muro/NVDA') {
  localStorage.clear();
  history.replaceState(null, '', hash);
  render(
    <ProveedorEslabon cliente={cliente}>
      <ProveedorVivo cliente={vivo}>
        <App />
      </ProveedorVivo>
    </ProveedorEslabon>,
  );
  await waitFor(() => expect(document.querySelector('.cinta[aria-label="Cinta de precios"]')).toBeTruthy(), { timeout: 6000 });
  await waitFor(() => expect(document.querySelectorAll('.cargando').length).toBe(0), { timeout: 6000 });
}

const cinta = () => document.querySelector('.cinta')!.outerHTML;
const vigilancia = () => [...document.querySelectorAll('section.caja')].find((s) => /^Vigilancia/.test(s.querySelector('header .tit')?.textContent ?? ''))?.outerHTML ?? '';
const barra = () => document.querySelector('.barra-sup')!.outerHTML.replace(/\d{2}:\d{2}/g, 'HH:MM');

describe('ClienteVivo: conexión, validación y nada de órdenes', () => {
  it('sin relay (sin sesión) no abre socket, queda VACIO y reintenta en silencio', async () => {
    vi.useFakeTimers();
    let pedidas = 0;
    const c = new ClienteVivo({ obtenerSesion: async () => (pedidas++, null), crearSocket: () => { throw new Error('no debía abrir'); }, msReintento: 1000 });
    c.iniciar();
    await vi.advanceTimersByTimeAsync(3500);
    expect(pedidas).toBe(4);
    expect(c.obtener()).toBe(VACIO);
    c.detener();
  });

  it('manda solo el token y pings; valida lo que llega; al cerrarse vuelve a VACIO', async () => {
    const { cliente, sockets } = vivoFalso();
    const vistos: boolean[] = [];
    cliente.suscribir((e) => vistos.push(e.conectado));
    cliente.iniciar();
    await waitFor(() => expect(sockets.length).toBe(1));
    expect(sockets[0].url).toBe(SESION.url);
    sockets[0].abrir();
    expect(JSON.parse(sockets[0].enviados[0])).toEqual({ tipo: 'hola', token: TOKEN });
    sockets[0].llega({ tipo: 'hola', modo: 'iex', precios: { NVDA: precio(612.3), '<img src=x>': precio(1), MU: { p: -1, t: 'x', dia: HOY } }, meta: meta() });
    let e = cliente.obtener();
    expect(e.conectado && e.abierto).toBe(true);
    expect(Object.keys(e.precios)).toEqual(['NVDA']); // lo que no cuadra se descarta (dato, nunca instrucción)
    sockets[0].llega({ tipo: 'lote', precios: { MU: precio(701) }, meta: meta() });
    e = cliente.obtener();
    expect(Object.keys(e.precios).sort()).toEqual(['MU', 'NVDA']);
    sockets[0].llega({ tipo: 'orden', precios: { NVDA: precio(1) } }); // tipo desconocido: se ignora
    expect(cliente.obtener().precios.NVDA.p).toBe(612.3);
    for (const m of sockets[0].enviados) expect(['hola', 'ping']).toContain(JSON.parse(m).tipo);
    sockets[0].onclose?.({});
    expect(cliente.obtener()).toBe(VACIO);
    expect(vistos.at(-1)).toBe(false);
    cliente.detener();
  });

  it('solo acepta sesiones del relay en 127.0.0.1 con token largo', () => {
    expect(validarSesion(SESION)).toEqual(SESION);
    expect(validarSesion({ url: 'ws://evil.example:8765/', token: TOKEN })).toBeNull();
    expect(validarSesion({ url: 'wss://127.0.0.1:8765/', token: TOKEN })).toBeNull();
    expect(validarSesion({ url: SESION.url, token: 'corto' })).toBeNull();
  });

  it('el % del día se mide contra el cierre oficial y solo si el dato es de un día posterior', () => {
    const u = { unidadPrecio: 'usd' as const, meta: { simulado: false, generado: '', origen: '' }, sesion: CORTE };
    const e = { ...VACIO, conectado: true, abierto: true, precios: { NVDA: precio(611.49) as never, MU: precio(700, CORTE) as never } };
    const nvda = datoVivo(e, u, { ticker: 'NVDA', precio: 599.5, ultimaSesion: CORTE });
    expect(nvda?.variacionPct).toBe(2);
    expect(datoVivo(e, u, { ticker: 'MU', precio: 699.5, ultimaSesion: CORTE })).toBeNull(); // mismo día que el cierre
    expect(datoVivo({ ...e, abierto: false }, u, { ticker: 'NVDA', precio: 599.5, ultimaSesion: CORTE })).toBeNull();
    expect(datoVivo(e, { ...u, unidadPrecio: 'indice_base100' }, { ticker: 'NVDA', precio: 100, ultimaSesion: CORTE })).toBeNull();
    expect(velaVivo(nvda, CORTE)).toEqual({ t: HOY, o: 609.49, h: 612.49, l: 608.49, c: 611.49, v: 0 });
    expect(velaVivo(nvda, HOY)).toBeNull();
  });
});

describe('UI: sin relay = idéntico al cierre; con relay = EN VIVO con etiqueta', () => {
  it('sin relay y con el mercado cerrado la cinta, la vigilancia y la barra son idénticas al cierre', async () => {
    await montar(clienteReal(), null);
    const base = { cinta: cinta(), vig: vigilancia(), barra: barra() };
    expect(base.cinta).toMatch(`USD · CIERRE ${CORTE}`);
    cleanup();

    const sinRelay = vivoFalso(null); // el relay no está corriendo
    await montar(clienteReal(), sinRelay.cliente);
    expect({ cinta: cinta(), vig: vigilancia(), barra: barra() }).toEqual(base);
    expect(document.body.textContent).not.toMatch(/en vivo/i);
    cleanup();

    const cerrado = vivoFalso(); // relay arriba pero mercado cerrado (sábado)
    await montar(clienteReal(), cerrado.cliente);
    await waitFor(() => expect(cerrado.sockets.length).toBe(1));
    await act(async () => {
      cerrado.sockets[0].abrir();
      cerrado.sockets[0].llega({ tipo: 'hola', modo: 'iex', precios: { NVDA: precio(612, '2026-10-23', '2026-10-23T20:09:15Z') }, meta: meta(false) });
    });
    expect({ cinta: cinta(), vig: vigilancia(), barra: barra() }).toEqual(base);
    expect(document.body.textContent).not.toMatch(/en vivo/i);
  }, 30000);

  it('con relay y mercado abierto: precio y % en vivo en cinta, vigilancia y barra, etiqueta visible y sin controles de órdenes', async () => {
    const { cliente, sockets } = vivoFalso();
    await montar(clienteReal(), cliente);
    await waitFor(() => expect(sockets.length).toBe(1));
    await act(async () => {
      sockets[0].abrir();
      sockets[0].llega({ tipo: 'hola', modo: 'iex', precios: { NVDA: precio(611.49) }, meta: meta(true) });
    });
    const etq = document.querySelector('.cinta .etq-cinta')!;
    expect(etq.textContent).toBe(`${ETIQUETA_VIVO} · 11:31:02 ET`);
    const boton = [...document.querySelectorAll('.cinta button')].find((b) => b.querySelector('b')?.textContent === 'NVDA')!;
    expect(boton.className).toMatch(/vivo/);
    expect(boton.textContent).toMatch(/^NVDA611\.49\+2\.00\s?%$/);
    const spy = [...document.querySelectorAll('.cinta button')].find((b) => b.querySelector('b')?.textContent === 'SPY')!;
    expect(spy.textContent?.replace(/\s/g, '')).toBe(`SPY${CIERRE.SPY.toFixed(2)}+0.25%`); // sin dato en vivo: su cierre tal cual
    expect(vigilancia()).toMatch(/EN VIVO · IEX/);
    expect(vigilancia()).toMatch(/611\.49/);
    expect(barra()).toMatch(/611\.49/);
    expect(screen.getAllByText(/EN VIVO · IEX \(≈4 % del volumen\)/).length).toBeGreaterThan(1);
    const PROHIBIDO = /(comprar|vender|compra\b|venta\b|buy|sell|order|orden(?!ar)|operar|ejecutar|trade|submit|enviar|cancelar orden|dinero real|live)/i;
    const controles = [...document.querySelectorAll('button, [role="button"], a[href]')].map((c) => `${c.textContent} ${c.getAttribute('title') ?? ''} ${c.getAttribute('aria-label') ?? ''}`);
    expect(controles.filter((t) => PROHIBIDO.test(t))).toEqual([]);
    // Al caerse el relay, vuelve exactamente al cierre.
    await act(async () => sockets[0].onclose?.({}));
    expect(document.querySelector('.cinta .etq-cinta')!.textContent).toBe(`USD · CIERRE ${CORTE}`);
    expect(document.body.textContent).not.toMatch(/en vivo/i);
  }, 30000);

  it('el stream de prueba muestra FAKEPACA marcado como PRUEBA y no toca los precios del universo', async () => {
    const { cliente, sockets } = vivoFalso();
    await montar(clienteReal(), cliente);
    await waitFor(() => expect(sockets.length).toBe(1));
    await act(async () => {
      sockets[0].abrir();
      sockets[0].llega({ tipo: 'hola', modo: 'prueba', precios: { FAKEPACA: precio(134.56) }, meta: meta(true, 'prueba') });
    });
    expect(document.querySelector('.cinta .etq-cinta')!.textContent).toMatch(/PRUEBA v2\/test \(FAKEPACA, no es mercado\)/);
    expect(document.querySelector('.cinta .prueba-vivo')!.textContent).toMatch(/FAKEPACA134\.56PRUEBA/);
    expect(document.querySelectorAll('.cinta button.vivo').length).toBe(0);
  }, 30000);

  it('nada simulado se mezcla con lo vivo: con el cliente simulado no se pinta nada en vivo', async () => {
    const { cliente, sockets } = vivoFalso();
    await montar(new ClienteSimulado(lectorDisco, almacenMemoria()), cliente);
    await waitFor(() => expect(sockets.length).toBe(1));
    await act(async () => {
      sockets[0].abrir();
      sockets[0].llega({ tipo: 'hola', modo: 'iex', precios: { NVDA: precio(611.49) }, meta: meta(true) });
    });
    expect(document.querySelector('.cinta .etq-cinta')!.textContent).toMatch(/ÍNDICE 100 · SIM/);
    expect(document.body.textContent).not.toMatch(/en vivo/i);
  }, 30000);
});
