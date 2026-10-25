import type {
  ConsultaConocimiento,
  EstadoKillSwitch,
  EstadoOperacion,
  EstadoRiesgo,
  Grafo,
  EventosDia,
  Laboratorio,
  Macro,
  MercadoCapas,
  MetaExportacion,
  Portafolio,
  ResultadoConocimiento,
  Senales,
  SerieVelas,
  Universo,
} from './tipos';

/**
 * Contrato único entre el centro de mando y Eslabón.
 *
 * Es de **solo lectura** salvo acciones de control con confirmación y bitácora (ARQUITECTURA-NUBE §12):
 * por ahora solo el kill switch. A propósito NO existe ningún método para enviar, comprar, vender ni
 * cancelar órdenes: el candado de dinero real vive fuera del front (§7) y una prueba lo verifica.
 */
export interface ClienteEslabon {
  /** 'simulado' (mocks locales), 'archivos' (instantáneas reales de `public/datos/`) o 'api' (AWS). */
  readonly fuente: 'simulado' | 'archivos' | 'api';
  /** Aviso visible para la UI (p. ej. "no hay datos reales exportados; se muestra el simulado"). */
  readonly aviso?: string;

  /** Metadatos de la exportación (fecha de corte, cuadres). Solo clientes con datos reales; siempre sin caché. */
  exportacion?(): Promise<MetaExportacion>;
  /** Series macro vigentes (FRED). Solo clientes con datos reales. */
  macro?(): Promise<Macro>;

  universo(): Promise<Universo>;
  velas(ticker: string): Promise<SerieVelas>;
  grafo(): Promise<Grafo>;
  senales(): Promise<Senales>;
  posiciones(): Promise<Portafolio>;
  riesgo(): Promise<EstadoRiesgo>;
  laboratorio(): Promise<Laboratorio>;
  /** Índices por capa (correlación, mapa de calor por capa). */
  capas(): Promise<MercadoCapas>;
  /** Eventos del día y recientes, con las empresas que reaccionaron y por qué camino. */
  eventos(): Promise<EventosDia>;
  operacion(): Promise<EstadoOperacion>;
  buscarConocimiento(consulta: ConsultaConocimiento): Promise<ResultadoConocimiento>;

  /**
   * Activa o desactiva el kill switch. En el simulado solo cambia un estado en memoria del navegador.
   * En la API real irá contra el estado vivo en DynamoDB, con bitácora y confirmación (no envía órdenes).
   */
  cambiarKillSwitch(activo: boolean, motivo: string): Promise<EstadoKillSwitch>;
}

export class NoImplementado extends Error {
  constructor(que: string) {
    super(`${que}: endpoint aún no existe en AWS (ver front/README.md, "Pendientes para conectar a AWS")`);
    this.name = 'NoImplementado';
  }
}
