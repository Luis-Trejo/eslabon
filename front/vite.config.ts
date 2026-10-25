/// <reference types="vitest/config" />
import { readFileSync } from 'node:fs';
import type { IncomingMessage, ServerResponse } from 'node:http';
import { fileURLToPath } from 'node:url';
import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';

// Sesión del relay en vivo (D-033): el relay escribe URL + token por arranque en data/vivo/relay.json (fuera de git y
// fuera de public/, así nunca termina en dist/). Este middleware se la entrega SOLO a páginas de este mismo origen:
// Host local, sin Origin ajeno y Sec-Fetch-Site = same-origin (los navegadores lo mandan en fetch). Otra página web
// abierta en el navegador no puede leerla (CORS) ni conectarse al relay sin el token. Ver front/README.md.
const rutaSesionVivo = () => fileURLToPath(new URL('../data/vivo/relay.json', import.meta.url));
const PUERTOS = [5180, 5181];
const HOSTS = new Set(PUERTOS.flatMap((p) => [`127.0.0.1:${p}`, `localhost:${p}`]));
const ORIGENES = new Set([...HOSTS].map((h) => `http://${h}`));

export function middlewareSesionVivo(ruta: string) {
  return (req: IncomingMessage, res: ServerResponse, next: () => void) => {
    if ((req.url ?? '').split('?')[0] !== '/__vivo/sesion') return next();
    const sitio = req.headers['sec-fetch-site'];
    const origen = req.headers.origin;
    if (req.method !== 'GET' || !HOSTS.has(req.headers.host ?? '') || (sitio && sitio !== 'same-origin') || (origen && !ORIGENES.has(origen))) {
      res.statusCode = 403;
      res.end();
      return;
    }
    let s: { url?: unknown; token?: unknown; modo?: unknown };
    try {
      s = JSON.parse(readFileSync(ruta, 'utf8'));
    } catch {
      res.statusCode = 404; // el relay no está corriendo: el front se queda al cierre
      res.end();
      return;
    }
    res.setHeader('Content-Type', 'application/json; charset=utf-8');
    res.setHeader('Cache-Control', 'no-store');
    res.end(JSON.stringify({ url: s.url, token: s.token, modo: s.modo }));
  };
}

function sesionVivo(): Plugin {
  return {
    name: 'eslabon-sesion-vivo',
    configureServer: (s) => void s.middlewares.use(middlewareSesionVivo(rutaSesionVivo())),
    configurePreviewServer: (s) => void s.middlewares.use(middlewareSesionVivo(rutaSesionVivo())),
  };
}

// Centro de mando LOCAL (D-015): escucha solo en 127.0.0.1, sin servicios externos ni telemetría.
export default defineConfig({
  plugins: [react(), sesionVivo()],
  server: { host: '127.0.0.1', port: 5180, strictPort: true },
  preview: { host: '127.0.0.1', port: 5181, strictPort: true },
  build: { outDir: 'dist', sourcemap: false, chunkSizeWarningLimit: 900 },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
    setupFiles: ['src/pruebas/setup.ts'],
  },
});
