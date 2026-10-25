// Prueba de humo con los datos REALES de public/datos/ (los escribe scripts/front/exportar.py; no van a git).
// Si no hay exportación, se salta. Verifica que el front lee los JSON reales y que el muro carga sin errores.
import { existsSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

function comodin(): any {
  const f: any = new Proxy(() => f, {
    get: (_t, p) => (p === Symbol.toPrimitive ? () => 0 : p === 'then' ? undefined : p === 'nonempty' || p === 'empty' ? () => false : f),
    apply: () => f,
  });
  return f;
}
vi.mock('lightweight-charts', () => ({
  createChart: () => comodin(),
  createSeriesMarkers: () => comodin(),
  createTextWatermark: () => comodin(),
  CandlestickSeries: {}, LineSeries: {}, HistogramSeries: {}, ColorType: { Solid: 'solid' }, CrosshairMode: { Normal: 0 }, LineStyle: { Dashed: 2, Dotted: 1 },
}));
vi.mock('cytoscape', () => ({ default: () => comodin() }));

import App from '../App';
import { ProveedorEslabon } from '../contexto';
import { ClienteArchivos } from '../datos/clienteArchivos';
import { ClienteSimulado, type LectorJson } from '../datos/clienteSimulado';
import { almacenMemoria, lectorDisco } from './utiles';

const DIR = join(__dirname, '..', '..', 'public', 'datos');
const hay = existsSync(join(DIR, 'meta.json'));
const lectorDatos: LectorJson = async (ruta) => JSON.parse(await readFile(join(DIR, ruta), 'utf8'));

afterEach(cleanup);

describe.skipIf(!hay)('Humo con los datos reales exportados', () => {
  it('universo de 72 con precio, velas de cada uno y el muro carga', async () => {
    const c = new ClienteArchivos(lectorDatos, new ClienteSimulado(lectorDisco, almacenMemoria()));
    const meta = await c.exportacion();
    const u = await c.universo();
    expect(u.sesion).toBe(meta.fechaCorte);
    expect(u.instrumentos).toHaveLength(72);
    for (const i of u.instrumentos) {
      expect(i.precio).not.toBeNull();
      const v = await c.velas(i.ticker);
      expect(v.velas.at(-1)!.c).toBe(i.precio); // cuadre: universo = último cierre de sus velas
    }
    history.replaceState(null, '', '#muro/NVDA');
    render(<ProveedorEslabon cliente={c}><App /></ProveedorEslabon>);
    await screen.findByLabelText('Aula guía', {}, { timeout: 8000 });
    await waitFor(() => expect(screen.getAllByText(`datos al ${meta.fechaCorte} (cierre)`).length).toBeGreaterThan(0), { timeout: 8000 });
    await waitFor(() => expect(document.querySelectorAll('.cargando').length).toBe(0), { timeout: 8000 });
    expect(document.querySelector('.error')).toBeNull();
  }, 30000);
});
