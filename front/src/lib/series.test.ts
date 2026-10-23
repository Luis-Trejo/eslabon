import { describe, expect, it } from 'vitest';
import { correlacion, fuerzaRelativa, liquidezUsd, matrizCorrelacion, rango52, sma, volumenRelativo } from './series';
import { squarify } from './treemap';
import type { Vela } from '../datos/tipos';

const vela = (t: string, c: number, v = 100): Vela => ({ t, o: c, h: c + 1, l: c - 1, c, v });

describe('series', () => {
  it('sma no mira al futuro: el valor en t solo usa datos ≤ t', () => {
    const s = sma([1, 2, 3, 4, 100], 3);
    expect(s.slice(0, 2)).toEqual([null, null]);
    expect(s[2]).toBe(2);
    expect(s[3]).toBe(3); // no cambia aunque después venga un 100
  });

  it('correlación de una serie consigo misma es 1 y con la inversa es −1', () => {
    expect(correlacion([1, 2, 3, 5], [1, 2, 3, 5])).toBeCloseTo(1);
    expect(correlacion([1, 2, 3, 5], [-1, -2, -3, -5])).toBeCloseTo(-1);
    expect(correlacion([1, 1, 1], [1, 2, 3])).toBeNull();
    const m = matrizCorrelacion([[100, 101, 99, 102, 103], [50, 50.5, 49.5, 51, 51.5]], 4);
    expect(m[0][1]).toBeCloseTo(1, 5);
  });

  it('fuerza relativa arranca en 100 y sube si el activo le gana a la referencia', () => {
    const a = [vela('2026-01-01', 10), vela('2026-01-02', 12)];
    const b = [vela('2026-01-01', 100), vela('2026-01-02', 100), vela('2026-01-03', 100)];
    const fr = fuerzaRelativa(a, b);
    expect(fr[0].valor).toBe(100);
    expect(fr[1].valor).toBe(120);
  });

  it('rango de 52 semanas y volumen relativo', () => {
    const velas = Array.from({ length: 30 }, (_, i) => vela(`2026-01-${String(i + 1).padStart(2, '0')}`, 100 + i, i === 29 ? 300 : 100));
    const r = rango52(velas)!;
    expect(r.min).toBe(99);
    expect(r.max).toBe(130);
    expect(volumenRelativo(velas)).toBeCloseTo(3);
  });

  it('liquidez aproximada del CSV', () => {
    expect(liquidezUsd('>1000M')).toBe(2000e6);
    expect(liquidezUsd('200-1000M')).toBe(600e6);
    expect(liquidezUsd('<10M')).toBe(5e6);
  });
});

describe('treemap squarified', () => {
  it('cubre el área completa sin salirse y respeta proporciones', () => {
    const celdas = squarify([6, 6, 4, 3, 2, 2, 1].map((p, i) => ({ peso: p, dato: i })), { x: 0, y: 0, w: 600, h: 400 });
    expect(celdas).toHaveLength(7);
    const area = celdas.reduce((s, c) => s + c.w * c.h, 0);
    expect(area).toBeCloseTo(240000, 0);
    for (const c of celdas) {
      expect(c.x).toBeGreaterThanOrEqual(-1e-6);
      expect(c.y).toBeGreaterThanOrEqual(-1e-6);
      expect(c.x + c.w).toBeLessThanOrEqual(600 + 1e-6);
      expect(c.y + c.h).toBeLessThanOrEqual(400 + 1e-6);
    }
    const c0 = celdas.find((c) => c.dato === 0)!;
    expect((c0.w * c0.h) / area).toBeCloseTo(6 / 24, 5);
  });

  it('ignora pesos cero o negativos', () => {
    expect(squarify([{ peso: 0, dato: 'a' }, { peso: -1, dato: 'b' }], { x: 0, y: 0, w: 10, h: 10 })).toEqual([]);
  });
});
