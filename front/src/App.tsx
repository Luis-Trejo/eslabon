import { Suspense, lazy, useCallback, useEffect, useState, type ComponentType } from 'react';
import { Aula } from './aula/Aula';
import { BitacoraRapida } from './bitacora/BitacoraRapida';
import { Cinta } from './componentes/Cinta';
import { Navegacion, PanelActivo, useCliente, useTicker } from './contexto';
import Senales from './paneles/Senales';
import Riesgo from './paneles/Riesgo';
import Laboratorio from './paneles/Laboratorio';
import Operacion from './paneles/Operacion';
import Conocimiento from './paneles/Conocimiento';
import Bitacora from './paneles/Bitacora';

// Las vistas con librerías de gráficas se cargan bajo demanda para que el arranque sea rápido.
const Mercado = lazy(() => import('./paneles/Mercado'));
const Grafo = lazy(() => import('./paneles/Grafo'));
const Posiciones = lazy(() => import('./paneles/Posiciones'));
const Ficha = lazy(() => import('./vistas/Ficha'));
const QueMovio = lazy(() => import('./vistas/QueMovio'));
const Correlacion = lazy(() => import('./vistas/Correlacion'));
const Vigilancia = lazy(() => import('./vistas/Vigilancia'));
const MapaCalor = lazy(() => import('./vistas/MapaCalor'));
const MuroPerezoso = lazy(() => import('./vistas/Muro').then((m) => ({ default: m.Muro })));

export interface DefPanel {
  id: string;
  nombre: string;
  tecla: string;
  grupo: 'Mercado' | 'Cadena' | 'Modelo' | 'Sistema';
  Componente: ComponentType;
}

export const PANELES: DefPanel[] = [
  { id: 'mercado', nombre: 'Mercado', tecla: '1', grupo: 'Mercado', Componente: Mercado },
  { id: 'mapa', nombre: 'Mapa de calor', tecla: '2', grupo: 'Mercado', Componente: MapaCalor },
  { id: 'ficha', nombre: 'Ficha y gráfica', tecla: '3', grupo: 'Mercado', Componente: Ficha },
  { id: 'vigilancia', nombre: 'Vigilancia', tecla: '4', grupo: 'Mercado', Componente: Vigilancia },
  { id: 'quemovio', nombre: 'Qué movió hoy', tecla: '5', grupo: 'Mercado', Componente: QueMovio },
  { id: 'grafo', nombre: 'Grafo de la cadena', tecla: '6', grupo: 'Cadena', Componente: Grafo },
  { id: 'correlacion', nombre: 'Correlación entre capas', tecla: '7', grupo: 'Cadena', Componente: Correlacion },
  { id: 'senales', nombre: 'Señales y decisiones', tecla: '8', grupo: 'Modelo', Componente: Senales },
  { id: 'posiciones', nombre: 'Posiciones vs SPY', tecla: '9', grupo: 'Modelo', Componente: Posiciones },
  { id: 'riesgo', nombre: 'Riesgo', tecla: '0', grupo: 'Modelo', Componente: Riesgo },
  { id: 'laboratorio', nombre: 'Laboratorio', tecla: 'L', grupo: 'Modelo', Componente: Laboratorio },
  { id: 'operacion', nombre: 'Datos y operación', tecla: 'O', grupo: 'Sistema', Componente: Operacion },
  { id: 'conocimiento', nombre: 'Conocimiento', tecla: 'C', grupo: 'Sistema', Componente: Conocimiento },
  { id: 'bitacora', nombre: 'Bitácora de Kike', tecla: 'B', grupo: 'Sistema', Componente: Bitacora },
];

const MURO = 'muro';
const enIframe = () => typeof window !== 'undefined' && window.parent !== window;

/** Lee `#panel` o `#panel/TICKER` (p. ej. `#muro/NVDA`, `#ficha/TSM`). */
export function leerHash(h: string): { panel: string | null; ticker: string | null } {
  const [p, t] = h.replace(/^#/, '').split('/');
  const panel = p === MURO || PANELES.some((x) => x.id === p) ? p : null;
  const ticker = t && /^[A-Z0-9.\-]{1,10}$/.test(t.toUpperCase()) ? t.toUpperCase() : null;
  return { panel, ticker };
}

function Reloj() {
  const [ahora, setAhora] = useState(() => new Date());
  useEffect(() => {
    const t = setInterval(() => setAhora(new Date()), 15000);
    return () => clearInterval(t);
  }, []);
  const f = (tz: string) => new Intl.DateTimeFormat('es-MX', { timeZone: tz, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(ahora);
  const dia = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Mexico_City' }).format(ahora);
  return <span className="reloj">{dia} · CDMX {f('America/Mexico_City')} · ET {f('America/New_York')}</span>;
}

export default function App({ panelInicial = 'mercado' }: { panelInicial?: string }) {
  const cliente = useCliente();
  const [ticker, setTicker] = useTicker();
  const [activo, setActivo] = useState(() => {
    const { panel, ticker: t } = leerHash(typeof location !== 'undefined' ? location.hash : '');
    if (t) queueMicrotask(() => setTicker(t));
    return panel ?? panelInicial;
  });
  const [ultimoPanel, setUltimoPanel] = useState(activo === MURO ? 'mercado' : activo);
  const [aulaAbierta, setAulaAbierta] = useState(true);
  const [vueltaNotas, setVueltaNotas] = useState(0);
  const enMuro = activo === MURO;

  useEffect(() => {
    if (typeof history === 'undefined') return;
    const conTicker = enMuro || activo === 'ficha';
    history.replaceState(null, '', `#${activo}${conTicker ? `/${ticker}` : ''}`);
  }, [activo, ticker, enMuro]);

  const ir = useCallback((p: string) => {
    setActivo(p);
    if (p !== MURO) setUltimoPanel(p);
  }, []);

  const salirMuro = useCallback(() => {
    if (enIframe()) window.parent.postMessage('eslabon:cerrar', '*'); // el HUD de JARVIS cierra su capa
    else ir(ultimoPanel);
  }, [ir, ultimoPanel]);

  const navegar = useCallback(
    (p: string, t?: string) => {
      if (t) setTicker(t);
      if (!enMuro) ir(p); // en el muro solo cambia el ticker activo
    },
    [enMuro, ir, setTicker],
  );

  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (document.querySelector('.modal-fondo')) return; // hay un modal abierto
      const k = e.key.length === 1 ? e.key.toUpperCase() : e.key;
      if (k === 'M') return enMuro ? salirMuro() : ir(MURO);
      if (k === 'Escape' && enMuro) return salirMuro();
      if (enMuro) return; // dentro del muro, A la maneja la guía
      const p = PANELES.find((x) => x.tecla === k);
      if (p) ir(p.id);
      if (k === 'A') setAulaAbierta((v) => !v);
    };
    window.addEventListener('keydown', tecla);
    return () => window.removeEventListener('keydown', tecla);
  }, [enMuro, ir, salirMuro]);

  const modal = <BitacoraRapida alGuardar={() => setVueltaNotas((v) => v + 1)} />;

  if (enMuro) {
    return (
      <Navegacion.Provider value={navegar}>
        <Suspense fallback={<div className="cargando">cargando muro…</div>}>
          <MuroPerezoso salir={salirMuro} reloj={<Reloj />} fuente={cliente.fuente} irABitacora={enIframe() ? undefined : () => ir('bitacora')} vueltaNotas={vueltaNotas} />
        </Suspense>
        {modal}
      </Navegacion.Provider>
    );
  }

  const panel = PANELES.find((p) => p.id === activo) ?? PANELES[0];
  const { Componente } = panel;
  const grupos = [...new Set(PANELES.map((p) => p.grupo))];

  return (
    <Navegacion.Provider value={navegar}>
      <div className="app">
        <div className="banner-simulado" role="status">
          ◆ DATOS SIMULADOS · paper · sin dinero real ◆
        </div>
        <div className="barra-sup">
          <span className="marca">ESLABÓN<small>centro de mando · local</small></span>
          <span className={`chip ${cliente.fuente === 'simulado' ? 'simulado' : 'neutro'}`}>fuente: {cliente.fuente === 'simulado' ? 'ClienteSimulado (mock/)' : 'ClienteApi'}</span>
          <span className="chip neutro">modo paper</span>
          <span className="chip cian">activo: {ticker}</span>
          <span className="espacio" />
          <span className="teclas">1-9 · 0 · L O C B vistas · M muro · A aula</span>
          <Reloj />
        </div>
        <Cinta />
        <div className="cuerpo">
          <nav className="nav" aria-label="Vistas">
            {grupos.map((g) => (
              <div key={g} style={{ display: 'contents' }}>
                <div className="grupo-nav">{g}</div>
                {PANELES.filter((p) => p.grupo === g).map((p) => (
                  <button key={p.id} aria-current={p.id === activo ? 'page' : undefined} onClick={() => ir(p.id)}>
                    <kbd>{p.tecla}</kbd>
                    {p.nombre}
                  </button>
                ))}
              </div>
            ))}
            <button className="muro-btn" onClick={() => ir(MURO)} title="Vista para el monitor de 57 pulgadas (32:9)">
              <kbd>M</kbd>Modo muro
            </button>
          </nav>
          <main className="principal" key={panel.id}>
            <PanelActivo.Provider value={panel.id}>
              <Suspense fallback={<div className="cargando">cargando vista…</div>}>
                <Componente />
              </Suspense>
            </PanelActivo.Provider>
          </main>
          <Aula panel={panel.id} abierta={aulaAbierta} alternar={() => setAulaAbierta((v) => !v)} />
        </div>
      </div>
      {modal}
    </Navegacion.Provider>
  );
}
