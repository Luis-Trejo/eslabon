// Middleware de Vite que entrega la sesión del relay (/__vivo/sesion): solo a su mismo origen, sin caché.
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { middlewareSesionVivo } from '../../vite.config';

function pedir(ruta: string, headers: Record<string, string>, url = '/__vivo/sesion', method = 'GET') {
  const res = { statusCode: 200, cuerpo: '', cab: {} as Record<string, string>, setHeader(k: string, v: string) { this.cab[k] = v; }, end(x?: string) { this.cuerpo = x ?? ''; } };
  let siguio = false;
  middlewareSesionVivo(ruta)({ url, method, headers } as never, res as never, () => (siguio = true));
  return { ...res, siguio };
}

describe('/__vivo/sesion', () => {
  const dir = mkdtempSync(join(tmpdir(), 'vivo-'));
  const ruta = join(dir, 'relay.json');
  const token = 'x'.repeat(43);
  writeFileSync(ruta, JSON.stringify({ url: 'ws://127.0.0.1:8765/', token, modo: 'iex', pid: 1 }));
  const local = { host: '127.0.0.1:5180', 'sec-fetch-site': 'same-origin' };

  it('entrega URL y token al mismo origen, sin caché y sin otros campos', () => {
    const r = pedir(ruta, local);
    expect(r.statusCode).toBe(200);
    expect(JSON.parse(r.cuerpo)).toEqual({ url: 'ws://127.0.0.1:8765/', token, modo: 'iex' });
    expect(r.cab['Cache-Control']).toBe('no-store');
  });

  it('rechaza otros sitios, otros Host (DNS rebinding), otros Origin y métodos distintos de GET', () => {
    expect(pedir(ruta, { ...local, 'sec-fetch-site': 'cross-site' }).statusCode).toBe(403);
    expect(pedir(ruta, { ...local, host: 'evil.example:5180' }).statusCode).toBe(403);
    expect(pedir(ruta, { ...local, origin: 'http://evil.example' }).statusCode).toBe(403);
    expect(pedir(ruta, local, '/__vivo/sesion', 'POST').statusCode).toBe(403);
  });

  it('sin relay corriendo responde 404 y otras rutas siguen de largo', () => {
    expect(pedir(join(dir, 'no-existe.json'), local).statusCode).toBe(404);
    expect(pedir(ruta, local, '/datos/meta.json').siguio).toBe(true);
  });
});
