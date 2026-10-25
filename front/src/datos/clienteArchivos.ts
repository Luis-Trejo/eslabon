import type { ClienteEslabon } from './cliente';
import { ClienteSimulado, type LectorJson } from './clienteSimulado';
import type {
  ConMeta,
  ConsultaConocimiento,
  EstadoKillSwitch,
  Macro,
  MercadoCapas,
  MetaExportacion,
  SerieVelas,
  Universo,
} from './tipos';

/** Base de las instantáneas reales que escribe `scripts/front/exportar.py` (`front/public/datos/`). */
export const BASE_DATOS = `${import.meta.env?.BASE_URL ?? '/'}datos`.replace('//', '/');

const lectorFetch =
  (base: string): LectorJson =>
  async (ruta) => {
    const r = await fetch(`${base}/${ruta}`, { cache: 'no-cache' });
    if (!r.ok) throw new Error(`No se pudo leer ${base}/${ruta}: HTTP ${r.status}`);
    return r.json();
  };

export class FormaInvalida extends Error {
  constructor(que: string) {
    super(`datos/${que}: la forma no coincide con tipos.ts (vuelve a correr scripts/front/exportar.py)`);
    this.name = 'FormaInvalida';
  }
}

const esObj = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);

/** Valida lo mínimo para no pintar un archivo roto, y que el archivo se declare REAL (simulado = false). */
function validarReal<T extends ConMeta>(x: unknown, que: string, campos: string[]): T {
  if (!esObj(x) || !esObj(x.meta) || x.meta.simulado !== false) throw new FormaInvalida(que);
  for (const c of campos) if (!(c in x)) throw new FormaInvalida(`${que} (falta ${c})`);
  return x as unknown as T;
}

/**
 * Marca como SIMULADO lo que todavía no tiene datos reales y viene de `ClienteSimulado`, para que la UI nunca lo
 * presente como real aunque el resto del centro de mando sí lo sea.
 */
export function marcarSimulado<T extends ConMeta>(x: T): T {
  const nota = `${x.meta.nota ?? ''} [Sin datos reales todavía: viene de ClienteSimulado.]`.trim();
  return { ...x, meta: { ...x.meta, simulado: true, nota } };
}

/**
 * Cliente con PRECIOS REALES al cierre diario: lee las instantáneas JSON de `public/datos/` (universo, velas, capas,
 * macro y meta.json). Lo que aún no tiene datos reales (señales, posiciones, riesgo, laboratorio, grafo, eventos,
 * conocimiento, operación y kill switch) se delega en `ClienteSimulado` y sale con `meta.simulado = true`.
 * Solo lectura: no habla con ningún servicio externo.
 */
export class ClienteArchivos implements ClienteEslabon {
  readonly fuente = 'archivos' as const;
  private readonly leer: LectorJson;
  private readonly cache = new Map<string, Promise<unknown>>();
  readonly respaldo: ClienteEslabon;

  constructor(lector?: LectorJson, respaldo?: ClienteEslabon) {
    this.leer = lector ?? lectorFetch(BASE_DATOS);
    this.respaldo = respaldo ?? new ClienteSimulado();
  }

  private obtener<T>(ruta: string, validar: (x: unknown) => T): Promise<T> {
    let p = this.cache.get(ruta) as Promise<T> | undefined;
    if (!p) {
      p = this.leer(ruta).then(validar);
      p.catch(() => this.cache.delete(ruta));
      this.cache.set(ruta, p);
    }
    return p;
  }

  /** Siempre sin caché: el front la relee cada 5 minutos para saber si hay una exportación nueva. */
  async exportacion(): Promise<MetaExportacion> {
    const m = await this.leer('meta.json');
    if (!esObj(m) || typeof m.fechaCorte !== 'string' || !esObj(m.cuadres)) throw new FormaInvalida('meta.json');
    return m as unknown as MetaExportacion;
  }

  universo() {
    return this.obtener('universo.json', (x) => {
      const u = validarReal<Universo>(x, 'universo.json', ['sesion', 'unidadPrecio', 'instrumentos']);
      if (!Array.isArray(u.instrumentos) || u.instrumentos.length === 0) throw new FormaInvalida('universo.json');
      return u;
    });
  }

  velas(ticker: string) {
    if (!/^[A-Z0-9.\-]{1,10}$/.test(ticker)) return Promise.reject(new Error(`Ticker inválido: ${ticker}`));
    return this.obtener(`velas/${ticker}.json`, (x) => {
      const s = validarReal<SerieVelas>(x, `velas/${ticker}.json`, ['ticker', 'unidad', 'velas']);
      if (!Array.isArray(s.velas)) throw new FormaInvalida(`velas/${ticker}.json`);
      return s;
    });
  }

  capas() {
    return this.obtener('capas.json', (x) => validarReal<MercadoCapas>(x, 'capas.json', ['fechas', 'capas']));
  }

  macro() {
    return this.obtener('macro.json', (x) => validarReal<Macro>(x, 'macro.json', ['series']));
  }

  // ---- Sin datos reales todavía: delegados y marcados como SIMULADOS ----
  grafo() {
    return this.respaldo.grafo().then(marcarSimulado);
  }
  senales() {
    return this.respaldo.senales().then(marcarSimulado);
  }
  posiciones() {
    return this.respaldo.posiciones().then(marcarSimulado);
  }
  riesgo() {
    return this.respaldo.riesgo().then(marcarSimulado);
  }
  laboratorio() {
    return this.respaldo.laboratorio().then(marcarSimulado);
  }
  eventos() {
    return this.respaldo.eventos().then(marcarSimulado);
  }
  operacion() {
    return this.respaldo.operacion().then(marcarSimulado);
  }
  buscarConocimiento(consulta: ConsultaConocimiento) {
    return this.respaldo.buscarConocimiento(consulta).then(marcarSimulado);
  }
  /** Kill switch: sigue siendo el estado simulado del navegador (no hay estado vivo en AWS todavía). */
  cambiarKillSwitch(activo: boolean, motivo: string): Promise<EstadoKillSwitch> {
    return this.respaldo.cambiarKillSwitch(activo, motivo);
  }
}
