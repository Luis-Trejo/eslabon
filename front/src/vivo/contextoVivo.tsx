import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import type { Instrumento, Universo, Vela } from '../datos/tipos';
import { ClienteVivo, ETIQUETA_PRUEBA, ETIQUETA_VIVO, type EstadoVivo } from './clienteVivo';

/**
 * Capa en vivo sobre el tablero al cierre. Regla: si el relay no está o el mercado está cerrado, el contexto vale null
 * o `abierto = false` y TODO se ve exactamente como al cierre. Lo vivo solo se superpone sobre precios REALES (USD,
 * meta.simulado = false) y solo si es de un día posterior a la última sesión oficial exportada.
 */
const ContextoVivo = createContext<EstadoVivo | null>(null);

export function ProveedorVivo({ cliente, children }: { cliente: ClienteVivo | null; children: ReactNode }) {
  const [estado, setEstado] = useState<EstadoVivo | null>(null);
  useEffect(() => {
    if (!cliente) return;
    const quitar = cliente.suscribir((e) => setEstado(e.conectado ? e : null));
    cliente.iniciar();
    return () => {
      quitar();
      cliente.detener();
    };
  }, [cliente]);
  return <ContextoVivo.Provider value={estado}>{children}</ContextoVivo.Provider>;
}

export const useVivo = () => useContext(ContextoVivo);

export interface DatoVivo {
  precio: number;
  variacionPct: number | null;
  t: string;
  dia: string;
  origen: 'ws' | 'rest';
  o: number | null;
  h: number | null;
  l: number | null;
}

/** ¿El universo es de precios reales? (nunca se mezcla lo vivo con el simulado). */
const esReal = (u: Pick<Universo, 'unidadPrecio' | 'meta'> | null | undefined) => !!u && u.unidadPrecio === 'usd' && u.meta.simulado === false;

/** ¿Hay que mostrar algo en vivo? (relay conectado, mercado abierto y datos reales). */
export function vivoActivo(vivo: EstadoVivo | null, u: Pick<Universo, 'unidadPrecio' | 'meta'> | null | undefined): vivo is EstadoVivo {
  return !!vivo && vivo.conectado && vivo.abierto && esReal(u);
}

/**
 * Precio y % del día en vivo de un instrumento, o null (entonces se usa el cierre tal cual). El % se mide contra el
 * último cierre OFICIAL (el de la exportación), no contra el cierre de IEX.
 */
export function datoVivo(vivo: EstadoVivo | null, u: Pick<Universo, 'unidadPrecio' | 'meta' | 'sesion'> | null | undefined, inst: Pick<Instrumento, 'ticker' | 'precio' | 'ultimaSesion'> | undefined): DatoVivo | null {
  if (!inst || !vivoActivo(vivo, u)) return null;
  const x = vivo.precios[inst.ticker];
  const ultima = inst.ultimaSesion ?? u?.sesion;
  if (!x || !ultima || x.dia <= ultima) return null;
  const ref = inst.precio;
  const variacionPct = ref && ref > 0 ? Math.round((x.p / ref - 1) * 10000) / 100 : null;
  return { precio: x.p, variacionPct, t: x.t, dia: x.dia, origen: x.origen, o: x.o, h: x.h, l: x.l };
}

/** Vela del día en vivo (sin volumen: el de IEX es ~4 % del total y no se compara con el diario). */
export function velaVivo(d: DatoVivo | null, ultimaVela: string | undefined): Vela | null {
  if (!d || d.o == null || d.h == null || d.l == null || (ultimaVela && d.dia <= ultimaVela)) return null;
  return { t: d.dia, o: d.o, h: Math.max(d.h, d.precio, d.o), l: Math.min(d.l, d.precio, d.o), c: d.precio, v: 0 };
}

export function horaEt(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '—';
  return new Intl.DateTimeFormat('es-MX', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }).format(d) + ' ET';
}

export function textoVivo(vivo: EstadoVivo): string {
  return `${vivo.modo === 'prueba' ? ETIQUETA_PRUEBA : ETIQUETA_VIVO} · ${horaEt(vivo.ultimo)}`;
}

export function tituloVivo(vivo: EstadoVivo): string {
  const m = vivo.meta;
  return [
    'Precio en vivo del feed IEX (una sola bolsa, ≈4 % del volumen de EE. UU.): indicativo; el cierre oficial llega con la exportación nocturna.',
    'El % del día se mide contra el último cierre oficial. Volumen IEX no comparable con el diario. Uso personal: no compartir pantalla en vivo.',
    m ? `Relay: ${m.mensajesPorSeg} msg/s · último dato ${horaEt(m.ultimoMensaje)} · ${m.simbolosStream} por stream + ${m.simbolosRest} por snapshot (60 s).` : '',
  ].filter(Boolean).join('\n');
}

/** Etiqueta discreta "EN VIVO · IEX (≈4 % del volumen) · HH:MM:SS ET". No pinta nada si no hay vivo. */
export function EtiquetaVivo({ u }: { u: Pick<Universo, 'unidadPrecio' | 'meta'> | null | undefined }) {
  const vivo = useVivo();
  if (!vivoActivo(vivo, u)) return null;
  return <span className="chip vivo" title={tituloVivo(vivo)}><i className="luz-vivo" aria-hidden="true" />{textoVivo(vivo)}</span>;
}
