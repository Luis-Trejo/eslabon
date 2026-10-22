import { describe, expect, it } from 'vitest';
import { normalInv, sharpeMinimoPorSuerte } from './estadistica';

describe('normalInv', () => {
  it('reproduce cuantiles conocidos', () => {
    expect(normalInv(0.5)).toBeCloseTo(0, 8);
    expect(normalInv(0.975)).toBeCloseTo(1.959964, 5);
    expect(normalInv(0.01)).toBeCloseTo(-2.326348, 5);
    expect(() => normalInv(1)).toThrow();
  });
});

describe('sharpeMinimoPorSuerte', () => {
  it('es 0 sin selección (N ≤ 1)', () => {
    expect(sharpeMinimoPorSuerte(1, 2520)).toBe(0);
    expect(sharpeMinimoPorSuerte(0, 2520)).toBe(0);
  });

  it('sube con N y baja con T', () => {
    expect(sharpeMinimoPorSuerte(50, 2520)).toBeGreaterThan(sharpeMinimoPorSuerte(10, 2520));
    expect(sharpeMinimoPorSuerte(10, 5000)).toBeLessThan(sharpeMinimoPorSuerte(10, 1000));
  });

  it('coincide con el cálculo a mano (N=14, T=2520 → ≈ 0.55 anual)', () => {
    expect(sharpeMinimoPorSuerte(14, 2520)).toBeCloseTo(0.55, 1);
  });
});
