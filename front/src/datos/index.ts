import type { ClienteEslabon } from './cliente';
import { ClienteApi } from './clienteApi';
import { ClienteArchivos } from './clienteArchivos';
import { ClienteSimulado, type LectorJson } from './clienteSimulado';

export type { ClienteEslabon } from './cliente';
export { ClienteSimulado } from './clienteSimulado';
export { ClienteApi } from './clienteApi';
export { ClienteArchivos } from './clienteArchivos';

type Env = Record<string, string | undefined>;

export const AVISO_SIN_DATOS =
  'No hay datos reales exportados (falta /datos/meta.json): se muestra el SIMULADO. Corre "python scripts/front/exportar.py".';

/**
 * Elige el cliente según variables de entorno de Vite (síncrono, sin revisar si hay datos):
 * - VITE_FUENTE=api y VITE_API_BASE con URL → ClienteApi (aún sin endpoints).
 * - VITE_FUENTE=archivos → ClienteArchivos (instantáneas reales de public/datos/).
 * - Cualquier otro caso → ClienteSimulado.
 */
export function crearCliente(env: Env = import.meta.env): ClienteEslabon {
  if (env.VITE_FUENTE === 'api' && env.VITE_API_BASE) return new ClienteApi(env.VITE_API_BASE);
  if (env.VITE_FUENTE === 'archivos') return new ClienteArchivos();
  return new ClienteSimulado();
}

/**
 * Lo que usa el arranque: con VITE_FUENTE=archivos o sin VITE_FUENTE, usa los datos reales si existe
 * `/datos/meta.json`; si no existe, cae a ClienteSimulado con un aviso visible. VITE_FUENTE=simulado o api se respetan.
 */
export async function resolverCliente(env: Env = import.meta.env, lector?: LectorJson): Promise<ClienteEslabon> {
  const f = env.VITE_FUENTE;
  if (f === 'simulado' || (f === 'api' && env.VITE_API_BASE)) return crearCliente(env);
  const archivos = new ClienteArchivos(lector);
  try {
    await archivos.exportacion();
    return archivos;
  } catch {
    return new ClienteSimulado(undefined, undefined, AVISO_SIN_DATOS);
  }
}
