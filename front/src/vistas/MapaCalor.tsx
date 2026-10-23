import { useEffect, useMemo, useRef, useState } from 'react';
import { useCitas, useDatos, useNavegar, useTicker } from '../contexto';
import { Caja, Carga, ChipSimulado, TituloVista } from '../componentes/comunes';
import type { Instrumento, Universo } from '../datos/tipos';
import { capaTxt, claseSigno, nivel, varPct } from '../lib/formato';
import { liquidezUsd } from '../lib/series';
import { squarify } from '../lib/treemap';
import { colorVariacion } from '../lib/visual';

export type FiltroMapa = 'nucleo' | 'todos';
export type TamanoMapa = 'liquidez' | 'igual';

function useTamano<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [tam, setTam] = useState({ w: 0, h: 0 });
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const medir = () => setTam({ w: el.clientWidth, h: el.clientHeight });
    medir();
    if (typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(medir);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, tam] as const;
}

/** Peso de cada celda: raíz de la liquidez diaria aprox. (lineal, una mega se comería el mapa) o igual para todos. */
const pesoDe = (i: Instrumento, modo: TamanoMapa) => (modo === 'igual' ? 1 : Math.sqrt(liquidezUsd(i.liquidez)));

export function instrumentosMapa(u: Universo, filtro: FiltroMapa) {
  return u.instrumentos.filter((i) => i.precio != null && (filtro === 'todos' || i.anillo === 'nucleo'));
}

/** Treemap por capa (estilo Finviz): tamaño = liquidez, color = variación del día. Clic → ficha. */
export function MapaCalorCuerpo({ u, filtro = 'nucleo', tamano = 'liquidez', clase = '' }: { u: Universo; filtro?: FiltroMapa; tamano?: TamanoMapa; clase?: string }) {
  const [ref, { w, h }] = useTamano<HTMLDivElement>();
  const [activo] = useTicker();
  const navegar = useNavegar();
  const raiz = typeof document !== 'undefined' ? parseFloat(getComputedStyle(document.documentElement).fontSize) || 13 : 13;

  const grupos = useMemo(() => {
    const lista = instrumentosMapa(u, filtro);
    const m = new Map<string, Instrumento[]>();
    for (const i of lista) m.set(i.capa, [...(m.get(i.capa) ?? []), i]);
    return [...m.entries()].map(([capa, inst]) => ({
      capa,
      inst,
      peso: inst.reduce((s, i) => s + pesoDe(i, tamano), 0),
      media: inst.reduce((s, i) => s + (i.variacionPct ?? 0), 0) / inst.length,
    }));
  }, [u, filtro, tamano]);

  const celdasGrupo = useMemo(() => (w > 0 && h > 0 ? squarify(grupos.map((g) => ({ peso: g.peso, dato: g })), { x: 0, y: 0, w, h }) : []), [grupos, w, h]);
  const cab = Math.round(raiz * 1.25);

  return (
    <div ref={ref} className={`mapa ${clase}`} role="group" aria-label="Mapa de calor por capa">
      {celdasGrupo.map((g) => {
        const interior = { x: 0, y: g.h > cab * 2.5 ? cab : 0, w: g.w, h: g.h > cab * 2.5 ? g.h - cab : g.h };
        const celdas = squarify(g.dato.inst.map((i) => ({ peso: pesoDe(i, tamano), dato: i })), interior);
        return (
          <div key={g.dato.capa} className="grupo-mapa" style={{ left: g.x, top: g.y, width: g.w, height: g.h }}>
            {interior.y > 0 && (
              <span title={`${capaTxt(g.dato.capa)}: variación media ${varPct(g.dato.media)}`}>
                {capaTxt(g.dato.capa)} <b className={claseSigno(g.dato.media)}>{varPct(g.dato.media, 1)}</b>
              </span>
            )}
            {celdas.map((c) => {
              const i = c.dato;
              const lado = Math.min(c.w, c.h);
              const fs = Math.max(raiz * 0.62, Math.min(raiz * 1.7, lado / 3.6));
              const verTk = c.w > raiz * 2.2 && c.h > raiz * 1.3;
              const verVar = c.h > fs * 2.6 && c.w > raiz * 3;
              return (
                <button
                  key={i.ticker}
                  className={`celda ${i.ticker === activo ? 'activa' : ''}`}
                  style={{ left: c.x, top: c.y, width: c.w, height: c.h, background: colorVariacion(i.variacionPct), fontSize: fs }}
                  onClick={() => navegar('ficha', i.ticker)}
                  aria-label={`${i.ticker} ${varPct(i.variacionPct)}`}
                  title={`${i.ticker} · ${i.nombre}\n${capaTxt(i.capa)} · ${i.anillo}\n${nivel(i.precio, u.unidadPrecio)} · ${varPct(i.variacionPct)} · liquidez ${i.liquidez}`}
                >
                  {verTk && <b>{i.ticker}</b>}
                  {verVar && <small>{varPct(i.variacionPct, 1)}</small>}
                </button>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}

export function EscalaColor() {
  return (
    <span className="escala-color" aria-label="Escala de color de la variación del día">
      {[-3, -2, -1, 0, 1, 2, 3].map((v) => (
        <span key={v} style={{ display: 'inline-flex', flexDirection: 'column', alignItems: 'center' }}>
          <i style={{ background: colorVariacion(v) }} />
          {v > 0 ? `+${v}` : v}
        </span>
      ))}
      <span>%</span>
    </span>
  );
}

export function citasMapa(u: Universo, filtro: FiltroMapa) {
  const lista = instrumentosMapa(u, filtro);
  const suben = lista.filter((i) => (i.variacionPct ?? 0) > 0).length;
  const top = [...lista].sort((a, b) => (b.variacionPct ?? 0) - (a.variacionPct ?? 0));
  return [
    { etiqueta: 'Celdas en el mapa', valor: String(lista.length), origen: `${u.meta.origen} · instrumentos con precio${filtro === 'nucleo' ? ' del anillo núcleo' : ''}` },
    { etiqueta: 'Suben / bajan', valor: `${suben} / ${lista.length - suben}`, origen: `${u.meta.origen} · variacionPct (SINTÉTICO)` },
    { etiqueta: 'Más fuerte / más débil', valor: `${top[0]?.ticker} ${varPct(top[0]?.variacionPct)} · ${top.at(-1)?.ticker} ${varPct(top.at(-1)?.variacionPct)}`, origen: `${u.meta.origen} · variacionPct` },
    { etiqueta: 'Tamaño de celda', valor: '√ liquidez diaria aprox.', origen: 'docs/universo-ia-v0.csv · liquidez_aprox_usd_dia (punto medio del rango)' },
  ];
}

export default function MapaCalor() {
  const universo = useDatos((c) => c.universo());
  return <Carga estado={universo}>{(u) => <Vista u={u} />}</Carga>;
}

function Vista({ u }: { u: Universo }) {
  const [filtro, setFiltro] = useState<FiltroMapa>('nucleo');
  const [tamano, setTamano] = useState<TamanoMapa>('liquidez');
  useCitas(citasMapa(u, filtro));
  return (
    <>
      <TituloVista titulo="Mapa de calor">
        <ChipSimulado meta={u.meta} />
        <span className="sub">sesión {u.sesion} · tamaño = liquidez · color = variación del día</span>
      </TituloVista>
      <div className="filtros">
        <div className="seg-btn" role="group" aria-label="Universo del mapa">
          <button aria-pressed={filtro === 'nucleo'} onClick={() => setFiltro('nucleo')}>Núcleo</button>
          <button aria-pressed={filtro === 'todos'} onClick={() => setFiltro('todos')}>Todo con precio</button>
        </div>
        <div className="seg-btn" role="group" aria-label="Tamaño de celda">
          <button aria-pressed={tamano === 'liquidez'} onClick={() => setTamano('liquidez')}>Por liquidez</button>
          <button aria-pressed={tamano === 'igual'} onClick={() => setTamano('igual')}>Igual</button>
        </div>
        <EscalaColor />
        <span className="tenue">clic en una celda → ficha de la empresa</span>
      </div>
      <Caja titulo={`Cadena de la IA por capa · ${instrumentosMapa(u, filtro).length} instrumentos`} sinRelleno>
        <MapaCalorCuerpo u={u} filtro={filtro} tamano={tamano} />
      </Caja>
      <p className="nota">{u.meta.nota}</p>
    </>
  );
}
