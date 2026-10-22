import { describe, expect, it } from 'vitest';
import { agregarNota, cambiarEstado, exportar, leerNotas, normalizaTickers, CLAVE_BITACORA } from './almacen';
import { almacenMemoria } from '../pruebas/utiles';

describe('Bitácora de Kike', () => {
  it('guarda notas con fecha y las devuelve, más reciente primero', () => {
    const a = almacenMemoria();
    agregarNota({ fechaObservacion: '2026-10-20', observacion: 'primera', tickers: 'nvda' }, a);
    agregarNota({ fechaObservacion: '2026-10-21', observacion: 'los de enfriamiento reaccionan un día después que NVDA', tickers: 'VRT, MOD; nvda' }, a);
    const notas = leerNotas(a);
    expect(notas).toHaveLength(2);
    expect(notas[0].tickers).toEqual(['VRT', 'MOD', 'NVDA']);
    expect(notas[0].estado).toBe('candidata');
    expect(a.getItem(CLAVE_BITACORA)).toContain('enfriamiento');
  });

  it('rechaza notas vacías o con fecha inválida', () => {
    const a = almacenMemoria();
    expect(() => agregarNota({ fechaObservacion: '2026-10-21', observacion: '  ', tickers: '' }, a)).toThrow();
    expect(() => agregarNota({ fechaObservacion: '21/10/2026', observacion: 'x', tickers: '' }, a)).toThrow();
  });

  it('descartar no borra (nada se borra)', () => {
    const a = almacenMemoria();
    const n = agregarNota({ fechaObservacion: '2026-10-21', observacion: 'x', tickers: '' }, a);
    const notas = cambiarEstado(n.id, 'descartada', a);
    expect(notas).toHaveLength(1);
    expect(notas[0].estado).toBe('descartada');
  });

  it('exporta JSON listo para volverse candidata a hipótesis', () => {
    const a = almacenMemoria();
    agregarNota({ fechaObservacion: '2026-10-21', observacion: 'x', tickers: 'TSM' }, a);
    const e = exportar(leerNotas(a), new Date('2026-10-22T04:00:00Z'));
    expect(e.tipo).toBe('eslabon.bitacora_kike');
    expect(e.notas[0].siguientePaso).toBe('pre-registro');
    expect(JSON.parse(JSON.stringify(e)).notas).toHaveLength(1);
  });

  it('tolera basura en el almacenamiento', () => {
    const a = almacenMemoria();
    a.setItem(CLAVE_BITACORA, '{no es json');
    expect(leerNotas(a)).toEqual([]);
    expect(normalizaTickers('<script>, nvda')).toEqual(['SCRIPT', 'NVDA']);
  });
});
