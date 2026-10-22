// Bitácora de Kike (F14): notas con fecha en localStorage, exportables a JSON como candidatas a hipótesis.
// Nada se borra (FUNCIONAL §6.2 regla 2): una nota se puede marcar "descartada", pero sigue en el archivo.

export interface NotaBitacora {
  id: string;
  creada: string; // ISO del momento en que se anotó
  fechaObservacion: string; // AAAA-MM-DD del día observado
  observacion: string;
  tickers: string[];
  estado: 'candidata' | 'descartada';
}

export const CLAVE_BITACORA = 'eslabon.bitacora.v1';
export const VERSION_EXPORTACION = 1;

const nuevoId = () =>
  globalThis.crypto?.randomUUID?.() ?? `n-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;

export function leerNotas(almacen: Storage = localStorage): NotaBitacora[] {
  try {
    const crudo = almacen.getItem(CLAVE_BITACORA);
    const datos: unknown = crudo ? JSON.parse(crudo) : [];
    return Array.isArray(datos) ? (datos as NotaBitacora[]).filter((n) => n && typeof n.observacion === 'string') : [];
  } catch {
    return [];
  }
}

function guardar(notas: NotaBitacora[], almacen: Storage) {
  almacen.setItem(CLAVE_BITACORA, JSON.stringify(notas));
}

export function normalizaTickers(texto: string): string[] {
  return [...new Set(texto.toUpperCase().split(/[\s,;]+/).map((t) => t.replace(/[^A-Z0-9.\-]/g, '')).filter((t) => t.length > 0 && t.length <= 10))];
}

export function agregarNota(
  datos: { fechaObservacion: string; observacion: string; tickers: string },
  almacen: Storage = localStorage,
  ahora = new Date(),
): NotaBitacora {
  const observacion = datos.observacion.trim();
  if (!observacion) throw new Error('La observación no puede ir vacía.');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(datos.fechaObservacion)) throw new Error('Fecha inválida (AAAA-MM-DD).');
  const nota: NotaBitacora = {
    id: nuevoId(),
    creada: ahora.toISOString(),
    fechaObservacion: datos.fechaObservacion,
    observacion: observacion.slice(0, 4000),
    tickers: normalizaTickers(datos.tickers),
    estado: 'candidata',
  };
  guardar([nota, ...leerNotas(almacen)], almacen);
  return nota;
}

export function cambiarEstado(id: string, estado: NotaBitacora['estado'], almacen: Storage = localStorage): NotaBitacora[] {
  const notas = leerNotas(almacen).map((n) => (n.id === id ? { ...n, estado } : n));
  guardar(notas, almacen);
  return notas;
}

/** Documento de exportación: entra a la rueda por la misma puerta que todo (pre-registro y validación). */
export function exportar(notas: NotaBitacora[], ahora = new Date()) {
  return {
    tipo: 'eslabon.bitacora_kike',
    version: VERSION_EXPORTACION,
    exportado: ahora.toISOString(),
    nota: 'Candidatas a hipótesis (F14). Cada una debe pre-registrarse antes de tocar datos; la intuición humana y la del modelo se tratan igual.',
    notas: notas.map((n) => ({ ...n, siguientePaso: n.estado === 'candidata' ? 'pre-registro' : 'ninguno' })),
  };
}
