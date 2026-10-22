import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import type { ClienteEslabon } from './datos';

/** Una cita del Aula: qué número está en pantalla y de qué dato sale. */
export interface Cita {
  etiqueta: string;
  valor: string;
  origen: string; // p. ej. "mock/riesgo.json · tema.peso"
}

interface CitasPanel {
  panel: string;
  citas: Cita[];
}

interface Ctx {
  cliente: ClienteEslabon;
  citas: CitasPanel;
  publicarCitas: (c: CitasPanel) => void;
}

const Contexto = createContext<Ctx | null>(null);
/** Id del panel que se está pintando (lo pone App), para que las citas no se mezclen entre paneles. */
export const PanelActivo = createContext('');

export function ProveedorEslabon({ cliente, children }: { cliente: ClienteEslabon; children: ReactNode }) {
  const [citas, publicarCitas] = useState<CitasPanel>({ panel: '', citas: [] });
  return <Contexto.Provider value={{ cliente, citas, publicarCitas }}>{children}</Contexto.Provider>;
}

function useCtx(): Ctx {
  const c = useContext(Contexto);
  if (!c) throw new Error('Falta <ProveedorEslabon>');
  return c;
}

export const useCliente = () => useCtx().cliente;
/** Citas publicadas por el panel indicado (vacío si el panel activo aún no publica). */
export function useCitasAula(panel: string): Cita[] {
  const { citas } = useCtx();
  return citas.panel === panel ? citas.citas : [];
}

/** Cada panel publica los números que muestra para que el Aula cite su origen. */
export function useCitas(citas: Cita[] | null) {
  const { publicarCitas } = useCtx();
  const panel = useContext(PanelActivo);
  const clave = citas ? JSON.stringify(citas) : '';
  useEffect(() => {
    publicarCitas({ panel, citas: citas ?? [] });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave, panel]);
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
