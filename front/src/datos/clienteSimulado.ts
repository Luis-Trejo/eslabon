import type { ClienteEslabon } from './cliente';
import type {
  ConsultaConocimiento,
  Documento,
  EstadoKillSwitch,
  EstadoOperacion,
  EstadoRiesgo,
  Grafo,
  EventosDia,
  Laboratorio,
  MercadoCapas,
  Meta,
  Portafolio,
  ResultadoConocimiento,
  Senales,
  SerieVelas,
  Universo,
} from './tipos';

/** Función que trae un JSON por ruta relativa (inyectable para pruebas). */
export type LectorJson = (ruta: string) => Promise<unknown>;

const lectorFetch =
  (base: string): LectorJson =>
  async (ruta) => {
    const r = await fetch(`${base}/${ruta}`, { cache: 'no-cache' });
    if (!r.ok) throw new Error(`No se pudo leer ${base}/${ruta}: HTTP ${r.status}`);
    return r.json();
  };

/** Normaliza texto para buscar sin acentos ni mayúsculas. */
export const normaliza = (s: string): string =>
  s
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase();

/**
 * Desfase de Nueva York para una fecha AAAA-MM-DD: "-04:00" en horario de verano de EE.UU.
 * (2.º domingo de marzo al 1.er domingo de noviembre) y "-05:00" el resto del año.
 */
export function desfaseEt(fecha: string): '-04:00' | '-05:00' {
  const [a, m, d] = fecha.split('-').map(Number);
  const domingo = (mes: number, n: number) => {
    const dow = new Date(Date.UTC(a, mes - 1, 1)).getUTCDay();
    return 1 + ((7 - dow) % 7) + 7 * (n - 1);
  };
  if (m < 3 || m > 11) return '-05:00';
  if (m > 3 && m < 11) return '-04:00';
  if (m === 3) return d >= domingo(3, 2) ? '-04:00' : '-05:00';
  return d < domingo(11, 1) ? '-04:00' : '-05:00';
}

/**
 * Filtro point-in-time del buscador de conocimiento (FUNCIONAL §6.2 regla 1):
 * solo cuenta lo que se **publicó** a más tardar al final del día T (23:59:59 hora de Nueva York).
 */
export function filtrarConocimiento(docs: Documento[], consulta: ConsultaConocimiento) {
  const corte = Date.parse(`${consulta.fecha}T23:59:59${desfaseEt(consulta.fecha)}`);
  const terminos = normaliza(consulta.texto).split(/\s+/).filter(Boolean);
  const coincide = (d: Documento) => {
    if (terminos.length === 0) return true;
    const pajar = normaliza([d.titulo, d.resumen, d.tipo, d.fuente, ...d.tickers].join(' '));
    return terminos.every((t) => pajar.includes(t));
  };
  const porTexto = docs.filter(coincide);
  const visibles = porTexto
    .filter((d) => Date.parse(d.publicado) <= corte)
    .sort((a, b) => Date.parse(b.publicado) - Date.parse(a.publicado));
  return { documentos: visibles, excluidosPorFecha: porTexto.length - visibles.length };
}

const CLAVE_KILL = 'eslabon.simulado.killSwitch.v1';

/**
 * Implementación con datos SIMULADOS: lee JSON de `front/public/mock/` (generados por
 * `npm run mocks`). No habla con ningún servicio externo.
 */
export class ClienteSimulado implements ClienteEslabon {
  readonly fuente = 'simulado' as const;
  private readonly leer: LectorJson;
  private readonly cache = new Map<string, Promise<unknown>>();
  private killLocal: EstadoKillSwitch | null = null;

  constructor(
    lector?: LectorJson,
    private readonly almacen: Storage | null = globalThis.localStorage ?? null,
    /** Aviso visible (p. ej. por qué se cayó al simulado). */
    readonly aviso?: string,
  ) {
    this.leer = lector ?? lectorFetch(`${import.meta.env?.BASE_URL ?? '/'}mock`.replace('//', '/'));
    try {
      const guardado = this.almacen?.getItem(CLAVE_KILL);
      if (guardado) this.killLocal = JSON.parse(guardado) as EstadoKillSwitch;
    } catch {
      this.killLocal = null;
    }
  }

  private obtener<T>(ruta: string): Promise<T> {
    let p = this.cache.get(ruta);
    if (!p) {
      p = this.leer(ruta);
      // Si falla, no se queda cacheado el error.
      p.catch(() => this.cache.delete(ruta));
      this.cache.set(ruta, p);
    }
    return p as Promise<T>;
  }

  universo() {
    return this.obtener<Universo>('universo.json');
  }

  velas(ticker: string) {
    if (!/^[A-Z0-9.\-]{1,10}$/.test(ticker)) return Promise.reject(new Error(`Ticker inválido: ${ticker}`));
    return this.obtener<SerieVelas>(`velas/${ticker}.json`);
  }

  grafo() {
    return this.obtener<Grafo>('grafo.json');
  }

  senales() {
    return this.obtener<Senales>('senales.json');
  }

  posiciones() {
    return this.obtener<Portafolio>('posiciones.json');
  }

  async riesgo(): Promise<EstadoRiesgo> {
    const base = await this.obtener<EstadoRiesgo>('riesgo.json');
    if (!this.killLocal) return base;
    return { ...base, killSwitch: this.killLocal };
  }

  laboratorio() {
    return this.obtener<Laboratorio>('laboratorio.json');
  }

  capas() {
    return this.obtener<MercadoCapas>('capas.json');
  }

  eventos() {
    return this.obtener<EventosDia>('eventos.json');
  }

  operacion() {
    return this.obtener<EstadoOperacion>('operacion.json');
  }

  async buscarConocimiento(consulta: ConsultaConocimiento): Promise<ResultadoConocimiento> {
    const base = await this.obtener<{ meta: Meta; documentos: Documento[] }>('conocimiento.json');
    const r = filtrarConocimiento(base.documentos, consulta);
    return { meta: base.meta, consulta, ...r };
  }

  async cambiarKillSwitch(activo: boolean, motivo: string): Promise<EstadoKillSwitch> {
    const limpio = motivo.trim();
    if (!limpio) throw new Error('El motivo es obligatorio: todo cambio del kill switch queda en bitácora.');
    const estado: EstadoKillSwitch = {
      activo,
      desde: new Date().toISOString(),
      motivo: limpio.slice(0, 500),
      cambiadoPor: 'Kike (centro de mando, SIMULADO)',
    };
    this.killLocal = estado;
    try {
      this.almacen?.setItem(CLAVE_KILL, JSON.stringify(estado));
    } catch {
      /* sin almacenamiento: queda solo en memoria */
    }
    return estado;
  }
}
