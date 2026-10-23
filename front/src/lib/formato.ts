// Formatos en español mexicano (separador de miles con coma, decimales con punto, como es-MX).
const nf = (dec: number) => new Intl.NumberFormat('es-MX', { minimumFractionDigits: dec, maximumFractionDigits: dec });

export const num = (x: number | null | undefined, dec = 2) => (x == null || !Number.isFinite(x) ? '—' : nf(dec).format(x));

/** Fracción → porcentaje (0.256 → "25.6 %"). */
export const pct = (x: number | null | undefined, dec = 1) => (x == null || !Number.isFinite(x) ? '—' : `${nf(dec).format(x * 100)} %`);

/** Valor ya en porcentaje con signo (1.23 → "+1.23 %"). */
export const varPct = (x: number | null | undefined, dec = 2) =>
  x == null || !Number.isFinite(x) ? '—' : `${x > 0 ? '+' : ''}${nf(dec).format(x)} %`;

export const usd = (x: number | null | undefined, dec = 2) =>
  x == null || !Number.isFinite(x) ? '—' : `${x < 0 ? '−' : ''}${nf(dec).format(Math.abs(x))} USD`;

export const claseSigno = (x: number | null | undefined) => (x == null ? 'tenue' : x > 0 ? 'sube' : x < 0 ? 'baja' : 'seg');

/** Fecha-hora ISO → "2026-10-21 22:45 ET" (Nueva York). */
export function fechaHoraEt(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const p = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).formatToParts(d);
  const g = (t: string) => p.find((x) => x.type === t)?.value ?? '';
  return `${g('year')}-${g('month')}-${g('day')} ${g('hour')}:${g('minute')} ET`;
}

/** Hoy en CDMX (AAAA-MM-DD). */
export function hoyCdmx(d = new Date()): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Mexico_City', year: 'numeric', month: '2-digit', day: '2-digit' }).format(d);
}

export const NOMBRE_CAPA: Record<string, string> = {
  L01_nube: 'L01 nube', L02_diseno: 'L02 diseño', L03_memoria: 'L03 memoria', L04_foundry: 'L04 foundry',
  L05_equipo: 'L05 equipo', L06_materiales: 'L06 materiales', L07_redes: 'L07 redes', L08_servidores: 'L08 servidores',
  L09_energia: 'L09 energía', L10_red_electrica: 'L10 red eléctrica', L11_enfriamiento: 'L11 enfriamiento',
  L12_agua: 'L12 agua', L13_reits: 'L13 REITs DC', L14_software: 'L14 software', L14_perdedores: 'L14 perdedores',
  ETF: 'ETF', ESPACIO: 'espacio', PRIVADA: 'privada', NO_COTIZA: 'no cotiza', EXTERNO: 'externo', ANONIMO: 'sin nombre',
  ETF_semis: 'ETF semis', ETF_red: 'ETF red eléctrica', ETF_contexto: 'ETF contexto',
};
export const capaTxt = (c: string) => NOMBRE_CAPA[c] ?? c;

/**
 * Nivel de precio con su unidad visible. Con datos SIMULADOS es un índice base 100 ("112.40 idx"); con datos reales,
 * USD. Nunca se muestra un índice sin la marca "idx", para que no se confunda con un precio.
 */
export function nivel(x: number | null | undefined, unidad: 'indice_base100' | 'usd' = 'indice_base100', dec = 2): string {
  if (x == null || !Number.isFinite(x)) return '—';
  return unidad === 'usd' ? `${nf(dec).format(x)} USD` : `${nf(dec).format(x)} idx`;
}

export const unidadTxt = (unidad: 'indice_base100' | 'usd' = 'indice_base100') =>
  unidad === 'usd' ? 'precio en USD' : 'índice base 100 (simulado, no es precio en USD)';

/** Multiplicador corto: 1.8 → "1.8×". */
export const veces = (x: number | null | undefined, dec = 1) => (x == null || !Number.isFinite(x) ? '—' : `${nf(dec).format(x)}×`);
