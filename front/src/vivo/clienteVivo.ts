/**
 * ClienteVivo: capa OPCIONAL de precios en vivo (feed IEX) que llega del relay local (scripts/vivo/relay.py, D-033).
 *
 * - Solo lectura: abre un WebSocket a ws://127.0.0.1:<puerto>/ y manda únicamente {tipo:'hola', token} y {tipo:'ping'}.
 *   No existe ningún método para órdenes (la prueba sinOrdenes lo verifica).
 * - La sesión (URL + token por arranque del relay) la entrega el servidor de Vite en `/__vivo/sesion` solo a su propio
 *   origen; si el relay no está, no hay sesión y el tablero se queda EXACTAMENTE como al cierre (reintenta en silencio).
 * - Todo lo que llega es dato, nunca instrucción: se valida la forma y se descarta lo que no cuadre.
 * - Nada de esto se guarda: vive en memoria del navegador.
 */

export interface PrecioVivo {
  /** Último precio (IEX). */
  p: number;
  /** Hora del último dato (ISO UTC). */
  t: string;
  /** Día de mercado del último dato (AAAA-MM-DD, ET). */
  dia: string;
  /** Vela del día en IEX (sesión regular); null si aún no abre. */
  o: number | null;
  h: number | null;
  l: number | null;
  /** 'ws' = stream (30 símbolos), 'rest' = snapshot cada 60 s. */
  origen: 'ws' | 'rest';
}

export interface MetaVivo {
  modo: 'iex' | 'prueba';
  abierto: boolean;
  conectado: boolean;
  mensajesPorSeg: number;
  mensajes: number;
  ultimoMensaje: string | null;
  ultimoSnapshot: string | null;
  reconexiones: number;
  simbolosStream: number;
  simbolosRest: number;
}

export interface EstadoVivo {
  /** Hay WebSocket abierto y autenticado con el relay local. */
  conectado: boolean;
  modo: 'iex' | 'prueba';
  /** Mercado abierto según el relay (IEX 8:00-17:00 ET con operaciones del día) o stream de prueba activo. */
  abierto: boolean;
  precios: Record<string, PrecioVivo>;
  meta: MetaVivo | null;
  /** Hora (ISO) del dato más reciente recibido. */
  ultimo: string | null;
}

export interface Sesion {
  url: string;
  token: string;
}

export interface SocketVivo {
  readonly readyState: number;
  send(datos: string): void;
  close(codigo?: number, motivo?: string): void;
  onopen: ((ev: unknown) => void) | null;
  onmessage: ((ev: { data: unknown }) => void) | null;
  onclose: ((ev: unknown) => void) | null;
  onerror: ((ev: unknown) => void) | null;
}

export interface OpcionesVivo {
  obtenerSesion?: () => Promise<Sesion | null>;
  crearSocket?: (url: string) => SocketVivo;
  msReintento?: number;
  msPing?: number;
}

export const ETIQUETA_VIVO = 'EN VIVO · IEX (≈4 % del volumen)';
export const ETIQUETA_PRUEBA = 'EN VIVO · PRUEBA v2/test (FAKEPACA, no es mercado)';

export const VACIO: EstadoVivo = Object.freeze({ conectado: false, modo: 'iex', abierto: false, precios: {}, meta: null, ultimo: null }) as EstadoVivo;

const URL_RELAY = /^ws:\/\/127\.0\.0\.1:\d{2,5}\/$/;
const TICKER = /^[A-Z][A-Z0-9.]{0,9}$/;
const DIA = /^\d{4}-\d{2}-\d{2}$/;

const num = (x: unknown): number | null => (typeof x === 'number' && Number.isFinite(x) ? x : null);

/** Sesión del relay desde el servidor de Vite (mismo origen). null si el relay no está corriendo. */
export async function sesionDesdeVite(): Promise<Sesion | null> {
  const r = await fetch('/__vivo/sesion', { cache: 'no-store', credentials: 'same-origin' });
  if (!r.ok) return null;
  return validarSesion(await r.json());
}

export function validarSesion(x: unknown): Sesion | null {
  const s = x as Partial<Sesion> | null;
  if (!s || typeof s.url !== 'string' || typeof s.token !== 'string') return null;
  if (!URL_RELAY.test(s.url) || s.token.length < 20 || s.token.length > 200) return null;
  return { url: s.url, token: s.token };
}

/** Valida un precio que llega del relay; null si no tiene la forma esperada. */
export function validarPrecio(x: unknown): PrecioVivo | null {
  const v = x as Record<string, unknown> | null;
  if (!v || typeof v !== 'object') return null;
  const p = num(v.p);
  if (p == null || p <= 0 || typeof v.t !== 'string' || typeof v.dia !== 'string' || !DIA.test(v.dia)) return null;
  if (Number.isNaN(Date.parse(v.t))) return null;
  return { p, t: v.t, dia: v.dia, o: num(v.o), h: num(v.h), l: num(v.l), origen: v.origen === 'rest' ? 'rest' : 'ws' };
}

function validarMeta(x: unknown): MetaVivo | null {
  const m = x as Record<string, unknown> | null;
  if (!m || typeof m !== 'object') return null;
  const txt = (v: unknown) => (typeof v === 'string' ? v : null);
  return {
    modo: m.modo === 'prueba' ? 'prueba' : 'iex', abierto: m.abierto === true, conectado: m.conectado === true,
    mensajesPorSeg: num(m.mensajesPorSeg) ?? 0, mensajes: num(m.mensajes) ?? 0, ultimoMensaje: txt(m.ultimoMensaje),
    ultimoSnapshot: txt(m.ultimoSnapshot), reconexiones: num(m.reconexiones) ?? 0,
    simbolosStream: num(m.simbolosStream) ?? 0, simbolosRest: num(m.simbolosRest) ?? 0,
  };
}

export class ClienteVivo {
  private estado: EstadoVivo = VACIO;
  private readonly oyentes = new Set<(e: EstadoVivo) => void>();
  private socket: SocketVivo | null = null;
  private espera: ReturnType<typeof setTimeout> | null = null;
  private latido: ReturnType<typeof setInterval> | null = null;
  private activo = false;
  private readonly opc: Required<OpcionesVivo>;

  constructor(opc: OpcionesVivo = {}) {
    this.opc = {
      obtenerSesion: opc.obtenerSesion ?? sesionDesdeVite,
      crearSocket: opc.crearSocket ?? ((url) => new WebSocket(url) as unknown as SocketVivo),
      msReintento: opc.msReintento ?? 15000,
      msPing: opc.msPing ?? 25000,
    };
  }

  obtener(): EstadoVivo {
    return this.estado;
  }

  suscribir(fn: (e: EstadoVivo) => void): () => void {
    this.oyentes.add(fn);
    return () => void this.oyentes.delete(fn);
  }

  iniciar(): void {
    if (this.activo) return;
    this.activo = true;
    void this.conectar();
  }

  detener(): void {
    this.activo = false;
    if (this.espera) clearTimeout(this.espera);
    if (this.latido) clearInterval(this.latido);
    this.espera = this.latido = null;
    const s = this.socket;
    this.socket = null;
    if (s) {
      s.onclose = null;
      s.close();
    }
    this.publicar(VACIO);
  }

  private publicar(e: EstadoVivo): void {
    this.estado = e;
    for (const f of this.oyentes) f(e);
  }

  private reintentar(): void {
    if (!this.activo || this.espera) return;
    this.espera = setTimeout(() => {
      this.espera = null;
      void this.conectar();
    }, this.opc.msReintento);
  }

  private async conectar(): Promise<void> {
    if (!this.activo) return;
    let sesion: Sesion | null = null;
    try {
      sesion = await this.opc.obtenerSesion();
    } catch {
      sesion = null;
    }
    if (!this.activo) return;
    if (!sesion) return this.reintentar();
    let s: SocketVivo;
    try {
      s = this.opc.crearSocket(sesion.url);
    } catch {
      return this.reintentar();
    }
    this.socket = s;
    const token = sesion.token;
    s.onopen = () => {
      s.send(JSON.stringify({ tipo: 'hola', token }));
      if (this.latido) clearInterval(this.latido);
      this.latido = setInterval(() => s.readyState === 1 && s.send(JSON.stringify({ tipo: 'ping' })), this.opc.msPing);
    };
    s.onmessage = (ev) => this.recibir(ev.data);
    s.onerror = () => undefined;
    s.onclose = () => {
      if (this.socket !== s) return;
      this.socket = null;
      if (this.latido) clearInterval(this.latido);
      this.latido = null;
      this.publicar(VACIO); // sin relay: el tablero vuelve a verse exactamente como al cierre
      this.reintentar();
    };
  }

  /** Procesa un mensaje del relay (público para pruebas). */
  recibir(datos: unknown): void {
    if (typeof datos !== 'string' || datos.length > 2_000_000) return;
    let m: Record<string, unknown>;
    try {
      m = JSON.parse(datos);
    } catch {
      return;
    }
    if (!m || typeof m !== 'object' || (m.tipo !== 'hola' && m.tipo !== 'lote')) return;
    const base = m.tipo === 'hola' ? {} : this.estado.precios;
    const precios: Record<string, PrecioVivo> = { ...base };
    const crudos = (m.precios ?? {}) as Record<string, unknown>;
    if (crudos && typeof crudos === 'object') {
      for (const [t, x] of Object.entries(crudos)) {
        const v = TICKER.test(t) ? validarPrecio(x) : null;
        if (v) precios[t] = v;
      }
    }
    const meta = validarMeta(m.meta) ?? this.estado.meta;
    const modo = m.modo === 'prueba' || meta?.modo === 'prueba' ? 'prueba' : m.tipo === 'hola' ? 'iex' : this.estado.modo;
    const ultimo = Object.values(precios).reduce<string | null>((a, x) => (a == null || Date.parse(x.t) > Date.parse(a) ? x.t : a), null);
    this.publicar({ conectado: true, modo, abierto: meta?.abierto === true, precios, meta, ultimo });
  }
}
