// Regla dura #1 (NORTE): nada de dinero real ni órdenes desde el front. ARQUITECTURA-NUBE §12: no hay botón de
// dinero real. Estas pruebas fallan si alguien agrega un control o método para comprar, vender u ordenar.
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

vi.mock('lightweight-charts', () => {
  const serie = { setData: () => undefined };
  return {
    createChart: () => ({
      addSeries: () => serie,
      priceScale: () => ({ applyOptions: () => undefined }),
      timeScale: () => ({ fitContent: () => undefined }),
      remove: () => undefined,
    }),
    CandlestickSeries: {}, LineSeries: {}, HistogramSeries: {}, ColorType: { Solid: 'solid' }, CrosshairMode: { Normal: 0 },
  };
});
vi.mock('cytoscape', () => ({
  default: () => ({ on: () => undefined, destroy: () => undefined, $: () => ({ select: () => undefined }) }),
}));

import App, { PANELES } from '../App';
import { ProveedorEslabon } from '../contexto';
import { ClienteSimulado } from '../datos/clienteSimulado';
import { ClienteApi } from '../datos/clienteApi';
import { almacenMemoria, lectorDisco } from './utiles';

const PROHIBIDO = /(comprar|vender|compra\b|venta\b|buy|sell|order|orden(?!ar)|operar|ejecutar|trade|submit|enviar|cancelar orden|dinero real|live)/i;

afterEach(cleanup);

describe('Sin controles de órdenes', () => {
  it('ninguna implementación de ClienteEslabon expone métodos de órdenes', () => {
    const metodos = [ClienteSimulado.prototype, ClienteApi.prototype].flatMap((p) => Object.getOwnPropertyNames(p));
    const malos = metodos.filter((m) => /(orden|order|compra|vend|buy|sell|enviar|submit|cancel|trade|ejecut)/i.test(m));
    expect(malos).toEqual([]);
  });

  it('el código fuente no tiene llamadas ni rutas de órdenes', () => {
    const archivos: string[] = [];
    const recorrer = (d: string) => {
      for (const n of readdirSync(d)) {
        const r = join(d, n);
        if (statSync(r).isDirectory()) recorrer(r);
        else if (/\.(ts|tsx)$/.test(n) && !/\.test\.tsx?$/.test(n)) archivos.push(r);
      }
    };
    recorrer(join(__dirname, '..'));
    expect(archivos.length).toBeGreaterThan(10);
    const patron = /(\/orders\b|placeOrder|submitOrder|enviarOrden|crearOrden|nuevaOrden|createOrder|alpaca|RADAR_LIVE\s*=|method:\s*['"](POST|PUT|DELETE)['"])/i;
    const hallazgos = archivos.filter((a) => patron.test(readFileSync(a, 'utf8')));
    expect(hallazgos).toEqual([]);
  });

  it('ningún panel pinta botones ni controles de comprar, vender u ordenar, y el banner de simulado está siempre', async () => {
    localStorage.clear();
    const cliente = new ClienteSimulado(lectorDisco, almacenMemoria());
    render(
      <ProveedorEslabon cliente={cliente}>
        <App />
      </ProveedorEslabon>,
    );
    for (const p of PANELES) {
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: new RegExp(p.nombre) }));
      });
      // espera a que el panel termine de cargar
      await waitFor(() => expect(document.querySelector('.cargando')).toBeNull(), { timeout: 4000 });
      expect(document.querySelector('.error')).toBeNull(); // el panel cargó de verdad
      expect(document.querySelector('main h1')?.textContent ?? '').not.toBe('');
      expect(screen.getByRole('status').textContent).toMatch(/DATOS SIMULADOS · paper · sin dinero real/);
      const controles = [
        ...document.querySelectorAll('button, [role="button"], input[type="submit"], input[type="button"], a[href]'),
      ];
      const textos = controles.map((c) => `${c.textContent ?? ''} ${(c as HTMLInputElement).value ?? ''} ${c.getAttribute('aria-label') ?? ''} ${c.getAttribute('title') ?? ''}`);
      const malos = textos.filter((t) => PROHIBIDO.test(t));
      expect({ panel: p.id, malos }).toEqual({ panel: p.id, malos: [] });
    }
  }, 30000);

  it('el kill switch pide confirmación con motivo y solo cambia el estado simulado', async () => {
    const cliente = new ClienteSimulado(lectorDisco, almacenMemoria());
    const espia = vi.spyOn(cliente, 'cambiarKillSwitch');
    render(
      <ProveedorEslabon cliente={cliente}>
        <App panelInicial="riesgo" />
      </ProveedorEslabon>,
    );
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^\d\s*Riesgo$/ }));
    });
    const activar = await screen.findByRole('button', { name: /Activar kill switch/ });
    fireEvent.click(activar);
    const confirmar = screen.getByRole('button', { name: /Confirmar activación/ });
    expect(confirmar).toHaveProperty('disabled', true); // sin motivo no se puede
    expect(espia).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText(/Motivo/), { target: { value: 'simulacro nocturno' } });
    await act(async () => {
      fireEvent.click(confirmar);
    });
    expect(espia).toHaveBeenCalledWith(true, 'simulacro nocturno');
    expect((await screen.findAllByText('ACTIVO')).length).toBeGreaterThan(0);
    expect(screen.getByRole('button', { name: /Desactivar kill switch/ })).toBeTruthy();
  });
});
