import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import type { ClienteEslabon } from './datos';

/** Una cita del Aula: qué número está en pantalla y de qué dato sale. */
export interface Cita {
  etiqueta: string;
  valor: string;
  origen: string; // p. ej. "mock/riesgo.json · tema.peso"
}

/** Observación que el Aula precarga para la Bitácora de Kike (F14). */
export interface BorradorBitacora {
  observacion: string;
  tickers: string;
  fechaObservacion?: string;
  /** De qué vista sale la sugerencia (queda en el texto de la nota). */
  origen?: string;
}

interface Ctx {
  cliente: ClienteEslabon;
  citas: Record<string, Cita[]>;
  publicarCitas: (panel: string, citas: Cita[]) => void;
  /** Ticker activo compartido por todas las vistas (mapa → ficha → gráfica → grafo). */
  ticker: string;
  setTicker: (t: string) => void;
  /** Borrador abierto de la bitácora rápida (null = cerrada). */
  borrador: BorradorBitacora | null;
  anotar: (b: BorradorBitacora | null) => void;
}

const Contexto = createContext<Ctx | null>(null);
/** Id del panel que se está pintando (lo pone App o el muro), para que las citas no se mezclen entre paneles. */
export const PanelActivo = createContext('');

export function ProveedorEslabon({ cliente, children, tickerInicial = 'NVDA' }: { cliente: ClienteEslabon; children: ReactNode; tickerInicial?: string }) {
  const [citas, setCitas] = useState<Record<string, Cita[]>>({});
  const [ticker, setTicker] = useState(tickerInicial);
  const [borrador, anotar] = useState<BorradorBitacora | null>(null);
  const publicarCitas = useCallback((panel: string, c: Cita[]) => setCitas((prev) => ({ ...prev, [panel]: c })), []);
  return (
    <Contexto.Provider value={{ cliente, citas, publicarCitas, ticker, setTicker, borrador, anotar }}>{children}</Contexto.Provider>
  );
}

function useCtx(): Ctx {
  const c = useContext(Contexto);
  if (!c) throw new Error('Falta <ProveedorEslabon>');
  return c;
}

export const useCliente = () => useCtx().cliente;
export function useTicker(): [string, (t: string) => void] {
  const c = useCtx();
  return [c.ticker, c.setTicker];
}
export function useBitacoraRapida(): [BorradorBitacora | null, (b: BorradorBitacora | null) => void] {
  const c = useCtx();
  return [c.borrador, c.anotar];
}

/** Citas publicadas por el panel indicado (vacío si el panel aún no publica). */
export function useCitasAula(panel: string): Cita[] {
  return useCtx().citas[panel] ?? [];
}

/** Cada panel publica los números que muestra para que el Aula cite su origen. */
export function useCitas(citas: Cita[] | null) {
  const { publicarCitas } = useCtx();
  const panel = useContext(PanelActivo);
  const clave = citas ? JSON.stringify(citas) : '';
  useEffect(() => {
    publicarCitas(panel, citas ?? []);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave, panel]);
}

/** Navegación entre vistas (la pone App; en el muro solo cambia el ticker activo). */
export type Navegar = (panel: string, ticker?: string) => void;
export const Navegacion = createContext<Navegar | null>(null);
export function useNavegar(): Navegar {
  const nav = useContext(Navegacion);
  const [, setTicker] = useTicker();
  return nav ?? ((_p, t) => t && setTicker(t));
}

export interface Estado<T> {
  datos: T | null;
  error: string | null;
  cargando: boolean;
  recargar: () => void;
}

/** Carga asíncrona simple contra el ClienteEslabon. */
export function useDatos<T>(fn: (c: ClienteEslabon) => Promise<T>, deps: unknown[] = []): Estado<T> {
  const cliente = useCliente();
  const [datos, setDatos] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);
  const [vuelta, setVuelta] = useState(0);
  const fnRef = useRef(fn);
  fnRef.current = fn;
  useEffect(() => {
    let vivo = true;
    setCargando(true);
    setError(null);
    fnRef
      .current(cliente)
      .then((d) => vivo && setDatos(d))
      .catch((e: unknown) => vivo && setError(e instanceof Error ? e.message : String(e)))
      .finally(() => vivo && setCargando(false));
    return () => {
      vivo = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cliente, vuelta, ...deps]);
  return { datos, error, cargando, recargar: () => setVuelta((v) => v + 1) };
}
