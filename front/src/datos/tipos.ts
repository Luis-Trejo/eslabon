// Tipos de la capa de datos del centro de mando.
// Reflejan las entidades de docs/FUNCIONAL.md §6 y los paneles de docs/ARQUITECTURA-NUBE.md §12.
// Toda respuesta trae `simulado` para que la UI nunca presente un dato inventado como real.

export type Anillo = 'nucleo' | 'periferia' | 'contexto';
export type Prioridad = 'P0' | 'P1' | 'P2' | '-';

export interface Meta {
  /** true si el dato es sintético (mock). La UI lo marca siempre. */
  simulado: boolean;
  /** Momento de generación del dato (ISO 8601). */
  generado: string;
  /** De dónde sale el dato: archivo mock o endpoint. */
  origen: string;
  nota?: string;
}

export interface ConMeta {
  meta: Meta;
}

/**
 * Unidad de los niveles de precio. Mientras no haya datos reales, las series SIMULADAS son un índice base 100
 * (100 = primera sesión de la serie) para que nadie confunda un nivel inventado con el precio real en USD.
 */
export type UnidadPrecio = 'indice_base100' | 'usd';

export interface Instrumento {
  ticker: string;
  nombre: string;
  capa: string; // L01_nube … L14_perdedores, ETF, PRIVADA, ESPACIO
  anillo: Anillo;
  prioridad: Prioridad;
  sicMx: string;
  liquidez: string;
  nota: string;
  /** Último cierre (en `Universo.unidadPrecio`); null para privadas (sin precio). */
  precio: number | null;
  /** Variación del día en %; null si no hay precio. */
  variacionPct: number | null;
  /** Rol en las pruebas (contexto = control/benchmark). */
  rol?: 'control' | 'operable' | 'observado';
  /** ETF contra el que se mide la fuerza relativa de su capa (SMH para chips, XLU para energía…). */
  etfReferencia?: string | null;
  /** Variación en % por horizonte (sesiones: 1d=1, 1s=5, 1m=21, 3m=63, 12m=252). Solo con datos reales. */
  variaciones?: Partial<Record<Horizonte, number | null>> | null;
  /** Última sesión con dato del ticker (AAAA-MM-DD); puede ser anterior a `Universo.sesion`. */
  ultimaSesion?: string | null;
}

export type Horizonte = '1d' | '1s' | '1m' | '3m' | '12m';

export interface Universo extends ConMeta {
  sesion: string; // AAAA-MM-DD de la última sesión
  unidadPrecio: UnidadPrecio;
  instrumentos: Instrumento[];
}

/** Vela diaria: tiempo AAAA-MM-DD, OHLC y volumen. */
export interface Vela {
  t: string;
  o: number;
  h: number;
  l: number;
  c: number;
  v: number;
}

export interface SerieVelas extends ConMeta {
  ticker: string;
  unidad: UnidadPrecio;
  /** Fecha en la que el índice vale 100 (solo si unidad = indice_base100). */
  baseFecha?: string;
  velas: Vela[];
}

export type TipoArista =
  | 'energia'
  | 'proveedor'
  | 'cliente'
  | 'nube'
  | 'inversion'
  | 'financiamiento'
  | 'arrendamiento'
  | 'adquisicion'
  | 'fusion';

export interface NodoGrafo {
  id: string;
  etiqueta: string;
  capa: string;
  anillo: Anillo;
  cotiza: boolean;
}

export interface AristaGrafo {
  id: string;
  /** Número de la fila en docs/investigacion/12-ecosistema-ia.md §C.3. */
  fila: number;
  origen: string; // quien vende
  destino: string; // quien compra
  tipo: TipoArista;
  tipoTexto: string;
  que: string;
  anuncio: string; // texto original de la columna "Anuncio" (puede ser "2025-07 / 2026-04-13" o "10-K FY26")
  fecha: string; // AAAA-MM-DD normalizada (primera fecha; aprox. si el original es mes o año fiscal)
  fechaAprox: boolean;
  fuente: string; // referencia [n] o "memoria"/"prensa"
  etiqueta: 'E' | 'NV' | 'E (LOI)' | 'E parcial' | 'E (nombre NV)' | 'E (nombres NV)';
}

export interface Grafo extends ConMeta {
  nodos: NodoGrafo[];
  aristas: AristaGrafo[];
}

export type ResultadoRiesgo = 'aprobada' | 'recortada' | 'rechazada';

export interface Decision {
  id: string;
  momento: string; // ISO con zona
  hipotesis: string;
  ticker: string;
  capa: string;
  accion: 'subir' | 'bajar' | 'mantener' | 'salir';
  pesoObjetivo: number; // fracción del capital pedida por la estrategia
  pesoFinal: number; // fracción tras el gestor de riesgo
  resultado: ResultadoRiesgo;
  porque: string;
  motivosRiesgo: string[];
}

/** Marca sobre las velas: una señal o decisión del modelo en una fecha. */
export interface MarcaSenal {
  ticker: string;
  t: string; // AAAA-MM-DD
  hipotesis: string;
  accion: Decision['accion'];
  resultado: ResultadoRiesgo;
  texto: string;
}

export interface Senales extends ConMeta {
  decisiones: Decision[];
  /** Señales históricas para pintar sobre las velas. */
  marcas: MarcaSenal[];
}

export interface Posicion {
  ticker: string;
  capa: string;
  cantidad: number;
  costoPromedio: number;
  precio: number;
  valor: number;
  peso: number;
  pnlDia: number;
  pnlTotal: number;
}

export interface PuntoCurva {
  t: string;
  cartera: number; // índice base 100
  spy: number; // índice base 100
}

export interface Portafolio extends ConMeta {
  modo: 'paper';
  broker: string;
  capitalUsd: number;
  efectivoUsd: number;
  pnlDiaUsd: number;
  pnlTotalUsd: number;
  posiciones: Posicion[];
  curva: PuntoCurva[];
}

export interface Exposicion {
  nombre: string;
  peso: number; // fracción del capital
  tope: number; // fracción
}

export interface EventoRiesgo {
  momento: string;
  tipo: 'recorte' | 'rechazo' | 'interruptor' | 'kill_switch' | 'datos' | 'info';
  detalle: string;
}

export interface EstadoKillSwitch {
  activo: boolean;
  desde: string | null;
  motivo: string | null;
  cambiadoPor: string | null;
}

export interface EstadoRiesgo extends ConMeta {
  topes: {
    temaIa: number;
    temaIaConInterruptor: number;
    capa: number;
    posicionEtf: number;
    posicionAccion: number;
    perdidaDiaria: number;
    drawdownPausa: number;
    drawdownFin: number;
  };
  tema: Exposicion;
  capas: Exposicion[];
  perdidaDiaPct: number;
  drawdownPct: number;
  drawdownMaxPct: number;
  correlacionVsSmh: number;
  interruptorBurbuja: {
    activo: boolean;
    retornoSmh2a: number; // fracción
    umbral: number; // fracción (1.0 = 100 %)
    nota: string;
  };
  killSwitch: EstadoKillSwitch;
  eventos: EventoRiesgo[];
}

export interface Hipotesis {
  id: string;
  familia: string;
  enunciado: string;
  escenario: 'A' | 'B' | 'transversal';
  estado: 'pre-registro' | 'backtest' | 'validacion' | 'paper' | 'archivada' | 'pendiente';
  /** 'sin corrida' = todavía no hay una corrida real registrada: no hay Sharpe, DSR, PBO ni veredicto que mostrar. */
  veredicto: 'archivar' | 'iterar' | 'pasar a paper' | 'sin veredicto' | 'sin corrida';
  /** Corrida real registrada (null = ninguna). */
  corrida: { id: string; fecha: string } | null;
  intentos: number;
  sharpeObservado: number | null; // anual
  observaciones: number; // sesiones en la muestra fuera de muestra
  dsr: number | null; // probabilidad 0-1
  pbo: number | null; // probabilidad 0-1
  conSesgoSeleccion: boolean;
  nota: string;
  /** Alcance: tickers y capas que usa la hipótesis (para la ficha de empresa). */
  tickers: string[];
  capas: string[];
}

export interface Laboratorio extends ConMeta {
  familiasAbiertasAnio: number;
  presupuestoFamiliasAnio: number;
  hipotesis: Hipotesis[];
}

export interface Pipeline {
  id: string;
  nombre: string;
  horario: string;
  estado: 'ok' | 'retrasado' | 'falla' | 'pendiente';
  ultimaIngesta: string | null;
  filas: number | null;
  calidad: string;
  destino: string;
}

export interface GastoServicio {
  servicio: string;
  usd: number;
}

export interface EstadoOperacion extends ConMeta {
  pipelines: Pipeline[];
  gasto: {
    mes: string;
    acumuladoUsd: number;
    pronosticoUsd: number;
    topeUsd: number;
    alertas: number[]; // umbrales en fracción: 0.5, 0.8, 1.0
    frenoAl: number; // 1.2 = 120 %
    porServicio: GastoServicio[];
  };
}

export interface Documento {
  id: string;
  tipo: string; // 8-K, 6-K, 10-K, comunicado, prensa, venta mensual…
  tickers: string[];
  titulo: string;
  resumen: string;
  ocurrio: string; // cuándo pasó (AAAA-MM-DD)
  publicado: string; // cuándo se supo (ISO)
  ingerido: string; // cuándo entró al sistema (ISO)
  fuente: string;
  etiqueta: 'EVIDENCIA' | 'NO VERIFICADO' | 'SIMULADO';
}

export interface ConsultaConocimiento {
  texto: string;
  /** Fecha de corte T (AAAA-MM-DD). Solo se devuelven documentos con publicado <= fin del día T. */
  fecha: string;
}

export interface ResultadoConocimiento extends ConMeta {
  consulta: ConsultaConocimiento;
  documentos: Documento[];
  excluidosPorFecha: number;
}

/** Índice equiponderado por capa (base 100), para correlación y comparación entre capas. */
export interface IndiceCapa {
  id: string;
  n: number;
  etf: string;
  serie: number[]; // alineada con MercadoCapas.fechas
}

export interface MercadoCapas extends ConMeta {
  fechas: string[];
  capas: IndiceCapa[];
}

/** Cómo reaccionó un ticker a un evento y por qué camino le llegó. */
export interface Reaccion {
  ticker: string;
  capa: string;
  variacionPct: number | null;
  relacion: string; // "origen del evento", "arista fila 1: CEG → MSFT (energía)", "misma capa (simpatía)"…
  aristaId: string | null;
}

export interface EventoMercado {
  id: string;
  sesion: string;
  publicado: string; // ISO con zona
  ticker: string;
  tipo: string;
  titulo: string;
  resumen: string;
  etiqueta: 'EVIDENCIA' | 'NO VERIFICADO' | 'SIMULADO';
  reacciones: Reaccion[];
  /** Misma capa que casi no se movió: candidatos a reaccionar tarde (o a no reaccionar). */
  rezagados: { ticker: string; capa: string; variacionPct: number | null }[];
}

export interface EventosDia extends ConMeta {
  sesion: string;
  eventos: EventoMercado[];
}

/** Serie macro (FRED) con su último valor publicado. */
export interface SerieMacro {
  id: string;
  nombre: string;
  unidad: string;
  valor: number | null;
  fecha: string | null;
  previo: number | null;
  fechaPrevio: string | null;
}

export interface Macro extends ConMeta {
  series: SerieMacro[];
}

export type EstadoCuadre = 'ok' | 'aviso' | 'falla';

/**
 * `datos/meta.json`: lo escribe `scripts/front/exportar.py` al final de cada exportación (el front lo vigila para
 * recargar cuando cambia la fecha de corte). Datos de CIERRE DIARIO, no tiempo real.
 */
export interface MetaExportacion {
  version: number;
  /** Última sesión exportada (AAAA-MM-DD, cierre). */
  fechaCorte: string;
  /** Hora de la exportación (ISO con zona, CDMX). */
  exportado: string;
  tipo: 'cierre_diario';
  nota: string;
  ventana: { desde: string; hasta: string; sesiones: number; anios: number };
  tickers: { universo: number; conVelas: number };
  fuentes: { tabla: string; fuente: string; uso: string }[];
  cuadres: {
    estado: EstadoCuadre;
    criticos: string[];
    avisos: string[];
    /** Cierres crudos de las dos fuentes de precios en la última sesión. */
    cruceFuentes: {
      sesion: string;
      filas: number;
      coincidenPct: number | null;
      tolerancia: string;
      difMaxPct: number | null;
      difMaxTicker: string | null;
      estado: EstadoCuadre;
    };
    tickersUltimaSesion: { esperados: number; conDato: number; faltan: string[]; estado: EstadoCuadre };
    barrasDudosas: { enSilver: number; exportadas: string[]; estado: EstadoCuadre };
    [otro: string]: unknown;
  };
  athena?: { consultas: number; bytesEscaneados: number; usdAprox: number };
  archivos: string[];
}
