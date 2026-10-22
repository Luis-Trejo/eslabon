// Estadística mínima para el panel de Laboratorio.

/** Inversa de la normal estándar (aproximación de Acklam, error relativo < 1.2e-9). */
export function normalInv(p: number): number {
  if (!(p > 0 && p < 1)) throw new RangeError('p debe estar en (0, 1)');
  const a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239];
  const b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572];
  const c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783];
  const d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
  const bajo = 0.02425;
  if (p < bajo) {
    const q = Math.sqrt(-2 * Math.log(p));
    return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
  }
  if (p > 1 - bajo) return -normalInv(1 - p);
  const q = p - 0.5;
  const r = q * q;
  return ((((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q) / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
}

const EULER = 0.5772156649015329;

/**
 * "Sharpe mínimo por suerte": el Sharpe anual máximo que se espera encontrar entre N intentos
 * **sin ninguna ventaja real** (Bailey y López de Prado, 2014, base del Deflated Sharpe Ratio):
 *
 *   SR0 = sqrt(V) · [ (1 − γ) · Φ⁻¹(1 − 1/N) + γ · Φ⁻¹(1 − 1/(N·e)) ]
 *
 * con V ≈ 1/T (varianza del Sharpe por periodo bajo la nula, sin sesgo ni curtosis) y anualizado × sqrt(252).
 * Un Sharpe observado por debajo de SR0 es indistinguible de la suerte de haber probado N variantes.
 * Con N ≤ 1 no hay selección: SR0 = 0.
 */
export function sharpeMinimoPorSuerte(intentos: number, observaciones: number, periodosAnio = 252): number {
  if (!(intentos > 1) || !(observaciones > 1)) return 0;
  const z = (1 - EULER) * normalInv(1 - 1 / intentos) + EULER * normalInv(1 - 1 / (intentos * Math.E));
  return Math.sqrt(periodosAnio / observaciones) * z;
}
