// Cálculos sobre series diarias. Funciones puras, sin look-ahead: cada valor en t usa solo datos ≤ t.
import type { Vela } from '../datos/tipos';

/** Media móvil simple de n sesiones; null mientras no hay n datos. */
export function sma(valores: number[], n: number): (number | null)[] {
  const out: (number | null)[] = [];
  let suma = 0;
  for (let i = 0; i < valores.length; i++) {
    suma += valores[i];
    if (i >= n) suma -= valores[i - n];
    out.push(i + 1 >= n ? suma / n : null);
  }
  return out;
}

/** Retornos simples diarios: r[i] = v[i+1]/v[i] − 1 (longitud n−1). */
export function retornos(valores: number[]): number[] {
  const r: number[] = [];
  for (let i = 1; i < valores.length; i++) r.push(valores[i] / valores[i - 1] - 1);
  return r;
}

/** Correlación de Pearson; null si no hay datos suficientes o varianza cero. */
export function correlacion(a: number[], b: number[]): number | null {
  const n = Math.min(a.length, b.length);
  if (n < 3) return null;
  let ma = 0;
  let mb = 0;
  for (let i = 0; i < n; i++) {
    ma += a[i];
    mb += b[i];
  }
  ma /= n;
  mb /= n;
  let num = 0;
  let da = 0;
  let db = 0;
  for (let i = 0; i < n; i++) {
    num += (a[i] - ma) * (b[i] - mb);
    da += (a[i] - ma) ** 2;
    db += (b[i] - mb) ** 2;
  }
  if (da === 0 || db === 0) return null;
  return num / Math.sqrt(da * db);
}

/** Matriz de correlación de retornos de las últimas `ventana` sesiones. */
export function matrizCorrelacion(series: number[][], ventana: number): (number | null)[][] {
  const rets = series.map((s) => retornos(s.slice(-(ventana + 1))));
  return rets.map((a) => rets.map((b) => correlacion(a, b)));
}

/**
 * Fuerza relativa: cierre del activo / cierre de la referencia, alineado por fecha y reescalado a 100 en la
 * primera fecha común. Arriba de 100 = le ganó a la referencia desde ese día.
 */
export function fuerzaRelativa(activo: Vela[], referencia: Vela[]): { t: string; valor: number }[] {
  const ref = new Map(referencia.map((v) => [v.t, v.c]));
  const comunes = activo.filter((v) => ref.has(v.t));
  if (comunes.length === 0) return [];
  const base = comunes[0].c / ref.get(comunes[0].t)!;
  return comunes.map((v) => ({ t: v.t, valor: Math.round(((v.c / ref.get(v.t)!) / base) * 10000) / 100 }));
}

/** Rango de las últimas 252 sesiones (52 semanas) y dónde está el último cierre dentro de él (0 a 1). */
export function rango52(velas: Vela[]) {
  const ult = velas.slice(-252);
  if (ult.length === 0) return null;
  const min = Math.min(...ult.map((v) => v.l));
  const max = Math.max(...ult.map((v) => v.h));
  const ultimo = ult[ult.length - 1].c;
  return { min, max, ultimo, posicion: max > min ? (ultimo - min) / (max - min) : 0.5, sesiones: ult.length };
}

/** Volumen del último día contra el promedio de las `n` sesiones previas (1.0 = normal). */
export function volumenRelativo(velas: Vela[], n = 20): number | null {
  if (velas.length < n + 1) return null;
  const previas = velas.slice(-(n + 1), -1);
  const prom = previas.reduce((s, v) => s + v.v, 0) / n;
  return prom > 0 ? velas[velas.length - 1].v / prom : null;
}

/** Variación porcentual entre el cierre de hace `n` sesiones y el último. */
export function variacionN(velas: Vela[], n: number): number | null {
  if (velas.length <= n) return null;
  const a = velas[velas.length - 1 - n].c;
  return (velas[velas.length - 1].c / a - 1) * 100;
}

/** Liquidez aproximada del CSV ("200-1000M") → USD/día aproximado, para dimensionar el mapa de calor. */
export function liquidezUsd(txt: string): number {
  const t = txt.replace(/\s/g, '');
  if (t.startsWith('>')) return 2000e6;
  if (t.startsWith('<')) return 5e6;
  const m = /^(\d+)-(\d+)M$/.exec(t);
  if (m) return ((Number(m[1]) + Number(m[2])) / 2) * 1e6;
  return 20e6;
}
