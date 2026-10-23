import { NoImplementado, type ClienteEslabon } from './cliente';
import type {
  ConsultaConocimiento,
  EstadoKillSwitch,
  EstadoOperacion,
  EstadoRiesgo,
  Grafo,
  EventosDia,
  Laboratorio,
  MercadoCapas,
  Portafolio,
  ResultadoConocimiento,
  Senales,
  SerieVelas,
  Universo,
} from './tipos';

/**
 * Cliente para los endpoints futuros en AWS (API Gateway HTTP + Lambda, ARQUITECTURA-NUBE §12).
 * Preparado pero SIN implementar: cada método documenta la ruta prevista y lanza `NoImplementado`.
 *
 * Al implementarlo:
 * - Autenticación con Cognito (token en memoria, nunca en localStorage ni en el código).
 * - Validar la forma de cada respuesta antes de pintarla y respetar `meta.simulado`.
 * - Todo texto que venga de fuentes externas (noticias, filings) se muestra como dato, nunca como HTML.
 */
export class ClienteApi implements ClienteEslabon {
  readonly fuente = 'api' as const;
  readonly base: string;

  constructor(base: string) {
    const limpia = base.trim().replace(/\/+$/, '');
    if (!/^https:\/\//.test(limpia) && !/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?/.test(limpia)) {
      throw new Error('VITE_API_BASE debe ser https:// (o http://127.0.0.1 para pruebas locales)');
    }
    this.base = limpia;
  }

  /** GET /universo */
  universo(): Promise<Universo> {
    return Promise.reject(new NoImplementado('GET /universo'));
  }
  /** GET /velas/{ticker}?desde=AAAA-MM-DD */
  velas(ticker: string): Promise<SerieVelas> {
    return Promise.reject(new NoImplementado(`GET /velas/${ticker}`));
  }
  /** GET /grafo?al=AAAA-MM-DD */
  grafo(): Promise<Grafo> {
    return Promise.reject(new NoImplementado('GET /grafo'));
  }
  /** GET /senales?sesion=AAAA-MM-DD */
  senales(): Promise<Senales> {
    return Promise.reject(new NoImplementado('GET /senales'));
  }
  /** GET /posiciones (paper vía adaptador de broker + DynamoDB) */
  posiciones(): Promise<Portafolio> {
    return Promise.reject(new NoImplementado('GET /posiciones'));
  }
  /** GET /riesgo */
  riesgo(): Promise<EstadoRiesgo> {
    return Promise.reject(new NoImplementado('GET /riesgo'));
  }
  /** GET /laboratorio */
  laboratorio(): Promise<Laboratorio> {
    return Promise.reject(new NoImplementado('GET /laboratorio'));
  }
  /** GET /capas?desde=AAAA-MM-DD (índices por capa calculados en gold) */
  capas(): Promise<MercadoCapas> {
    return Promise.reject(new NoImplementado('GET /capas'));
  }
  /** GET /eventos?sesion=AAAA-MM-DD (kn_events + reacción medida contra el mercado y la capa) */
  eventos(): Promise<EventosDia> {
    return Promise.reject(new NoImplementado('GET /eventos'));
  }
  /** GET /operacion (Step Functions, ops, Cost Explorer) */
  operacion(): Promise<EstadoOperacion> {
    return Promise.reject(new NoImplementado('GET /operacion'));
  }
  /** GET /conocimiento?q=...&al=AAAA-MM-DD (S3 Vectors + kn_*, filtro published_at <= T) */
  buscarConocimiento(consulta: ConsultaConocimiento): Promise<ResultadoConocimiento> {
    return Promise.reject(new NoImplementado(`GET /conocimiento?al=${consulta.fecha}`));
  }
  /** POST /riesgo/kill-switch { activo, motivo } — con confirmación y bitácora; no envía órdenes. */
  cambiarKillSwitch(activo: boolean, motivo: string): Promise<EstadoKillSwitch> {
    void motivo;
    return Promise.reject(new NoImplementado(`POST /riesgo/kill-switch (activo=${activo})`));
  }
}
