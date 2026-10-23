import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { ClienteSimulado, desfaseEt, filtrarConocimiento } from './clienteSimulado';
import { ClienteApi } from './clienteApi';
import { NoImplementado } from './cliente';
import { crearCliente } from './index';
import { almacenMemoria, lectorDisco } from '../pruebas/utiles';

const cliente = () => new ClienteSimulado(lectorDisco, almacenMemoria());

describe('ClienteSimulado: universo', () => {
  it('trae los 184 tickers del CSV más SPCX y dos privadas, todo marcado como simulado', async () => {
    const u = await cliente().universo();
    expect(u.meta.simulado).toBe(true);
    const csv = readFileSync(join(__dirname, '..', '..', '..', 'docs', 'universo-ia-v0.csv'), 'utf8').trim().split(/\r?\n/).slice(1);
    const tickersCsv = csv.map((l) => l.split(',')[1]);
    expect(tickersCsv).toHaveLength(184);
    const tickers = new Set(u.instrumentos.map((i) => i.ticker));
    for (const t of tickersCsv) expect(tickers.has(t)).toBe(true);
    expect(tickers.has('SPCX')).toBe(true);
    expect(u.instrumentos).toHaveLength(187);
  });

  it('asigna anillos según FUNCIONAL §6.5', async () => {
    const u = await cliente().universo();
    const por = (t: string) => u.instrumentos.find((i) => i.ticker === t)!;
    expect(por('SPY').anillo).toBe('contexto');
    expect(por('SMH').anillo).toBe('contexto');
    expect(por('NVDA').anillo).toBe('nucleo'); // L02 P0
    expect(por('CORZ').anillo).toBe('periferia'); // P2
    expect(por('PLTR').anillo).toBe('periferia'); // L14 no es núcleo
    expect(por('ANTHROPIC').precio).toBeNull();
    const nucleo = u.instrumentos.filter((i) => i.anillo === 'nucleo').length;
    expect(nucleo).toBeGreaterThan(90);
    expect(nucleo).toBeLessThan(125);
  });
});

describe('ClienteSimulado: velas', () => {
  it('devuelve velas OHLC coherentes y consistentes con la variación del universo', async () => {
    const c = cliente();
    const [s, u] = await Promise.all([c.velas('NVDA'), c.universo()]);
    expect(s.meta.simulado).toBe(true);
    expect(s.velas.length).toBeGreaterThan(100);
    for (const v of s.velas) {
      expect(v.l).toBeLessThanOrEqual(Math.min(v.o, v.c));
      expect(v.h).toBeGreaterThanOrEqual(Math.max(v.o, v.c));
    }
    const fechas = s.velas.map((v) => v.t);
    expect([...fechas].sort()).toEqual(fechas);
    expect(fechas.at(-1)).toBe(u.sesion);
    expect(u.instrumentos.find((i) => i.ticker === 'NVDA')!.precio).toBe(s.velas.at(-1)!.c);
  });

  it('rechaza tickers con caracteres raros (no arma rutas arbitrarias)', async () => {
    await expect(cliente().velas('../riesgo')).rejects.toThrow(/inválido/);
  });
});

describe('ClienteSimulado: grafo, señales, riesgo, laboratorio, operación', () => {
  it('cada arista apunta a nodos existentes y trae evidencia y fecha', async () => {
    const g = await cliente().grafo();
    const ids = new Set(g.nodos.map((n) => n.id));
    expect(g.aristas.length).toBeGreaterThanOrEqual(45);
    for (const a of g.aristas) {
      expect(ids.has(a.origen) && ids.has(a.destino)).toBe(true);
      expect(a.fecha).toMatch(/^\d{4}-\d{2}-\d{2}$/);
      expect(a.fuente.length).toBeGreaterThan(0);
      expect(a.etiqueta).toMatch(/^(E|NV)/);
    }
  });

  it('las decisiones incluyen rechazos y recortes del gestor con motivo', async () => {
    const s = await cliente().senales();
    const rech = s.decisiones.filter((d) => d.resultado === 'rechazada');
    expect(rech.length).toBeGreaterThan(0);
    for (const d of s.decisiones) {
      if (d.resultado !== 'aprobada') expect(d.motivosRiesgo.length).toBeGreaterThan(0);
      if (d.resultado === 'rechazada') expect(d.pesoFinal).toBe(0);
      expect(d.pesoFinal).toBeLessThanOrEqual(d.pesoObjetivo);
    }
  });

  it('riesgo usa los topes 60 % por tema y 25 % por capa y respeta los topes en la cartera simulada', async () => {
    const r = await cliente().riesgo();
    expect(r.topes.temaIa).toBe(0.6);
    expect(r.topes.capa).toBe(0.25);
    expect(r.tema.peso).toBeLessThanOrEqual(r.tema.tope);
    for (const c of r.capas) expect(c.peso).toBeLessThanOrEqual(c.tope);
    expect(r.killSwitch.activo).toBe(false);
  });

  it('el gasto del mes queda contra el tope de 50 USD', async () => {
    const o = await cliente().operacion();
    expect(o.gasto.topeUsd).toBe(50);
    const suma = o.gasto.porServicio.reduce((s, x) => s + x.usd, 0);
    expect(suma).toBeCloseTo(o.gasto.acumuladoUsd, 2);
  });

  it('el laboratorio trae N de intentos por hipótesis', async () => {
    const l = await cliente().laboratorio();
    expect(l.hipotesis.some((h) => h.intentos > 1)).toBe(true);
    expect(l.presupuestoFamiliasAnio).toBe(12);
  });
});

describe('Conocimiento point-in-time', () => {
  it('no devuelve nada publicado después del día T', async () => {
    const c = cliente();
    const r = await c.buscarConocimiento({ texto: 'META', fecha: '2025-06-30' });
    expect(r.documentos.length).toBeGreaterThan(0);
    for (const d of r.documentos) expect(Date.parse(d.publicado)).toBeLessThanOrEqual(Date.parse('2025-06-30T23:59:59-04:00'));
    expect(r.excluidosPorFecha).toBeGreaterThan(0); // VST→META 2026-01-09, CRWV→META…
    const despues = await c.buscarConocimiento({ texto: 'META', fecha: '2026-10-21' });
    expect(despues.documentos.length).toBe(r.documentos.length + r.excluidosPorFecha);
  });

  it('usa el desfase correcto de Nueva York (verano -04:00, invierno -05:00)', () => {
    expect(desfaseEt('2025-01-15')).toBe('-05:00');
    expect(desfaseEt('2025-03-08')).toBe('-05:00');
    expect(desfaseEt('2025-03-09')).toBe('-04:00'); // 2.º domingo de marzo de 2025
    expect(desfaseEt('2026-10-21')).toBe('-04:00');
    expect(desfaseEt('2026-11-01')).toBe('-05:00'); // 1.er domingo de noviembre de 2026
  });

  it('busca sin acentos ni mayúsculas', () => {
    const docs = [{ id: '1', tipo: '8-K', tickers: ['CEG'], titulo: 'Energía nuclear', resumen: '', ocurrio: '2024-01-01', publicado: '2024-01-01T16:30:00-04:00', ingerido: '2024-01-01T22:00:00-04:00', fuente: 'x', etiqueta: 'SIMULADO' as const }];
    expect(filtrarConocimiento(docs, { texto: 'ENERGIA', fecha: '2024-01-01' }).documentos).toHaveLength(1);
    expect(filtrarConocimiento(docs, { texto: 'energia', fecha: '2023-12-31' }).excluidosPorFecha).toBe(1);
  });
});

describe('Kill switch simulado', () => {
  it('exige motivo y solo cambia un estado local', async () => {
    const almacen = almacenMemoria();
    const c = new ClienteSimulado(lectorDisco, almacen);
    await expect(c.cambiarKillSwitch(true, '   ')).rejects.toThrow(/motivo/);
    const e = await c.cambiarKillSwitch(true, 'simulacro');
    expect(e.activo).toBe(true);
    expect((await c.riesgo()).killSwitch.activo).toBe(true);
    // persiste en el almacenamiento local y lo lee una instancia nueva
    expect((await new ClienteSimulado(lectorDisco, almacen).riesgo()).killSwitch.motivo).toBe('simulacro');
  });
});

describe('Selección de cliente y ClienteApi', () => {
  it('por defecto usa el simulado', () => {
    expect(crearCliente({}).fuente).toBe('simulado');
    expect(crearCliente({ VITE_FUENTE: 'api' }).fuente).toBe('simulado'); // sin URL no hay API
  });

  it('ClienteApi exige https y responde NoImplementado mientras no existan endpoints', async () => {
    expect(() => new ClienteApi('ftp://x')).toThrow(/https/);
    const api = crearCliente({ VITE_FUENTE: 'api', VITE_API_BASE: 'https://ejemplo.execute-api.us-east-1.amazonaws.com/' });
    expect(api.fuente).toBe('api');
    expect((api as ClienteApi).base).toBe('https://ejemplo.execute-api.us-east-1.amazonaws.com');
    await expect(api.universo()).rejects.toBeInstanceOf(NoImplementado);
    await expect(api.cambiarKillSwitch(true, 'x')).rejects.toBeInstanceOf(NoImplementado);
  });
});

describe('Correcciones de la revisión (precios y laboratorio)', () => {
  it('las series simuladas son índice base 100, nunca precio en USD', async () => {
    const c = cliente();
    const [u, s] = await Promise.all([c.universo(), c.velas('SPY')]);
    expect(u.unidadPrecio).toBe('indice_base100');
    expect(s.unidad).toBe('indice_base100');
    expect(s.baseFecha).toBe(s.velas[0].t);
    // la primera vela arranca cerca de 100 (el cierre previo vale 100)
    expect(Math.abs(s.velas[0].c - 100)).toBeLessThan(10);
    expect(s.velas.length).toBeGreaterThanOrEqual(252); // alcanza para 52 semanas
  });

  it('ninguna hipótesis sin corrida real trae Sharpe, DSR, PBO ni veredicto inventados', async () => {
    const l = await cliente().laboratorio();
    for (const h of l.hipotesis) {
      if (h.corrida) continue;
      expect(h.sharpeObservado).toBeNull();
      expect(h.dsr).toBeNull();
      expect(h.pbo).toBeNull();
      expect(h.veredicto).toBe('sin corrida');
    }
  });

  it('los eventos del día cuadran con las velas y sus aristas existen en el grafo', async () => {
    const c = cliente();
    const [ev, u, g] = await Promise.all([c.eventos(), c.universo(), c.grafo()]);
    const aristas = new Set(g.aristas.map((a) => a.id));
    const hoy = ev.eventos.filter((e) => e.sesion === u.sesion);
    expect(hoy.length).toBeGreaterThan(0);
    for (const e of hoy) {
      const origen = e.reacciones.find((r) => r.ticker === e.ticker)!;
      expect(origen.variacionPct).toBe(u.instrumentos.find((i) => i.ticker === e.ticker)!.variacionPct);
      for (const r of e.reacciones) if (r.aristaId) expect(aristas.has(r.aristaId)).toBe(true);
      expect(e.etiqueta).toBe('SIMULADO');
    }
  });

  it('los índices por capa están alineados con las fechas', async () => {
    const m = await cliente().capas();
    expect(m.capas.length).toBeGreaterThanOrEqual(14);
    for (const c of m.capas) expect(c.serie).toHaveLength(m.fechas.length);
  });
});
