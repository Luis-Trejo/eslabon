import type { ClienteEslabon } from './cliente';
import { ClienteApi } from './clienteApi';
import { ClienteSimulado } from './clienteSimulado';

export type { ClienteEslabon } from './cliente';
export { ClienteSimulado } from './clienteSimulado';
export { ClienteApi } from './clienteApi';

/**
 * Elige el cliente según variables de entorno de Vite:
 * - VITE_FUENTE=api y VITE_API_BASE con URL → ClienteApi (aún sin endpoints).
 * - Cualquier otro caso → ClienteSimulado (por defecto).
 */
export function crearCliente(env: Record<string, string | undefined> = import.meta.env): ClienteEslabon {
  if (env.VITE_FUENTE === 'api' && env.VITE_API_BASE) return new ClienteApi(env.VITE_API_BASE);
  return new ClienteSimulado();
}
