import type {
  ConsultaConocimiento,
  EstadoKillSwitch,
  EstadoOperacion,
  EstadoRiesgo,
  Grafo,
  Laboratorio,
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
  /** 'simulado' (mocks locales) o 'api' (AWS). */
  readonly fuente: 'simulado' | 'api';

  universo(): Promise<Universo>;
  velas(ticker: string): Promise<SerieVelas>;
  grafo(): Promise<Grafo>;
  senales(): Promise<Senales>;
  posiciones(): Promise<Portafolio>;
  riesgo(): Promise<EstadoRiesgo>;
  laboratorio(): Promise<Laboratorio>;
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
