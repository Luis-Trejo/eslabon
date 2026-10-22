import { Suspense, lazy, useEffect, useState, type ComponentType } from 'react';
import { Aula } from './aula/Aula';
import { PanelActivo, useCliente } from './contexto';
import Senales from './paneles/Senales';
import Riesgo from './paneles/Riesgo';
import Laboratorio from './paneles/Laboratorio';
import Operacion from './paneles/Operacion';
import Conocimiento from './paneles/Conocimiento';
import Bitacora from './paneles/Bitacora';

// Los paneles con librerías de gráficas se cargan bajo demanda para que el arranque sea rápido.
const Mercado = lazy(() => import('./paneles/Mercado'));
const Grafo = lazy(() => import('./paneles/Grafo'));
const Posiciones = lazy(() => import('./paneles/Posiciones'));

export interface DefPanel {
  id: string;
  nombre: string;
  tecla: string;
  Componente: ComponentType;
}

export const PANELES: DefPanel[] = [
  { id: 'mercado', nombre: 'Mercado', tecla: '1', Componente: Mercado },
  { id: 'grafo', nombre: 'Grafo de la cadena', tecla: '2', Componente: Grafo },
  { id: 'senales', nombre: 'Señales y decisiones', tecla: '3', Componente: Senales },
  { id: 'posiciones', nombre: 'Posiciones vs SPY', tecla: '4', Componente: Posiciones },
  { id: 'riesgo', nombre: 'Riesgo', tecla: '5', Componente: Riesgo },
  { id: 'laboratorio', nombre: 'Laboratorio', tecla: '6', Componente: Laboratorio },
  { id: 'operacion', nombre: 'Datos y operación', tecla: '7', Componente: Operacion },
  { id: 'conocimiento', nombre: 'Conocimiento', tecla: '8', Componente: Conocimiento },
  { id: 'bitacora', nombre: 'Bitácora de Kike', tecla: '9', Componente: Bitacora },
];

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
  const [activo, setActivo] = useState(() => {
    const h = typeof location !== 'undefined' ? location.hash.slice(1) : '';
    return PANELES.some((p) => p.id === h) ? h : panelInicial;
  });
  const [aulaAbierta, setAulaAbierta] = useState(true);

  useEffect(() => {
    if (typeof history !== 'undefined') history.replaceState(null, '', `#${activo}`);
  }, [activo]);

  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const p = PANELES.find((x) => x.tecla === e.key);
      if (p) setActivo(p.id);
      if (e.key.toLowerCase() === 'a') setAulaAbierta((v) => !v);
    };
    window.addEventListener('keydown', tecla);
    return () => window.removeEventListener('keydown', tecla);
  }, []);

  const panel = PANELES.find((p) => p.id === activo) ?? PANELES[0];
  const { Componente } = panel;

  return (
    <div className="app">
      <div className="banner-simulado" role="status">
        ◆ DATOS SIMULADOS · paper · sin dinero real ◆
      </div>
      <div className="barra-sup">
        <span className="marca">ESLABÓN<small>centro de mando · local</small></span>
        <span className={`chip ${cliente.fuente === 'simulado' ? 'simulado' : 'neutro'}`}>fuente: {cliente.fuente === 'simulado' ? 'ClienteSimulado (mock/)' : 'ClienteApi'}</span>
        <span className="chip neutro">modo paper</span>
        <span className="espacio" />
        <span className="tenue">teclas 1-9 paneles · A aula</span>
        <Reloj />
      </div>
      <div className="cuerpo">
        <nav className="nav" aria-label="Paneles">
          {PANELES.map((p) => (
            <button key={p.id} aria-current={p.id === activo ? 'page' : undefined} onClick={() => setActivo(p.id)}>
              <kbd>{p.tecla}</kbd>
              {p.nombre}
            </button>
          ))}
        </nav>
        <main className="principal" key={panel.id}>
          <PanelActivo.Provider value={panel.id}>
            <Suspense fallback={<div className="cargando">cargando panel…</div>}>
              <Componente />
            </Suspense>
          </PanelActivo.Provider>
        </main>
        <Aula panel={panel.id} abierta={aulaAbierta} alternar={() => setAulaAbierta((v) => !v)} />
      </div>
    </div>
  );
}
