import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import type { LectorJson } from '../datos/clienteSimulado';

export const DIR_MOCK = join(__dirname, '..', '..', 'public', 'mock');

/** Lector que toma los mocks del disco (en vez de fetch) para las pruebas. */
export const lectorDisco: LectorJson = async (ruta) => JSON.parse(await readFile(join(DIR_MOCK, ruta), 'utf8'));

/** Storage en memoria (independiente del de jsdom). */
export function almacenMemoria(): Storage {
  const m = new Map<string, string>();
  return {
    get length() {
      return m.size;
    },
    clear: () => m.clear(),
    getItem: (k) => (m.has(k) ? m.get(k)! : null),
    key: (i) => [...m.keys()][i] ?? null,
    removeItem: (k) => void m.delete(k),
    setItem: (k, v) => void m.set(k, String(v)),
  };
}
