import { useEffect, useMemo, useRef, useState } from 'react';
import { useCitas, useDatos, useNavegar, useTicker } from '../contexto';
import { Caja, Carga, ChipSimulado, TituloVista } from '../componentes/comunes';
import type { Horizonte, Instrumento, Universo } from '../datos/tipos';
import { capaTxt, claseSigno, nivel, varPct } from '../lib/formato';
import { liquidezUsd } from '../lib/series';
import { squarify } from '../lib/treemap';
import { colorVariacion } from '../lib/visual';

export type FiltroMapa = 'nucleo' | 'todos';

export const HORIZONTES: Horizonte[] = ['1d', '1s', '1m', '3m', '12m'];
const NOMBRE_HORIZONTE: Record<Horizonte, string> = { '1d': 'día', '1s': 'semana', '1m': 'mes', '3m': '3 meses', '12m': '12 meses' };
/** Tope de la escala de color por horizonte (≈ crece con la raíz del tiempo): ±3 % al día, ±50 % a 12 meses. */
export const TOPE_HORIZONTE: Record<Horizonte, number> = { '1d': 3, '1s': 6, '1m': 12, '3m': 20, '12m': 50 };

/** Variación del instrumento en el horizonte (1d = variacionPct; el resto solo existe con datos reales). */
export function varDe(i: Instrumento, h: Horizonte): number | null {
  if (h === '1d') return i.variacionPct;
  return i.variaciones?.[h] ?? null;
}

const conHorizontes = (u: Universo) => u.instrumentos.some((i) => i.variaciones != null);

/** Botones 1d/1s/1m/3m/12m; no aparece si los datos no traen horizontes (el simulado solo trae el día). */
export function SelectorHorizonte({ u, valor, cambiar }: { u: Universo; valor: Horizonte; cambiar: (h: Horizonte) => void }) {
  if (!conHorizontes(u)) return null;
  return (
    <span className="seg-btn" role="group" aria-label="Horizonte de la variación">
      {HORIZONTES.map((h) => (
        <button key={h} aria-pressed={valor === h} onClick={() => cambiar(h)} title={`Variación de ${NOMBRE_HORIZONTE[h]}`}>{h}</button>
      ))}
    </span>
  );
}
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
export function MapaCalorCuerpo({ u, filtro = 'nucleo', tamano = 'liquidez', horizonte = '1d', clase = '' }: { u: Universo; filtro?: FiltroMapa; tamano?: TamanoMapa; horizonte?: Horizonte; clase?: string }) {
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
      media: inst.reduce((s, i) => s + (varDe(i, horizonte) ?? 0), 0) / inst.length,
    }));
  }, [u, filtro, tamano, horizonte]);
  const tope = TOPE_HORIZONTE[horizonte];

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
              <span title={`${capaTxt(g.dato.capa)}: variación media (${horizonte}) ${varPct(g.dato.media)}`}>
                {capaTxt(g.dato.capa)} <b className={claseSigno(g.dato.media)}>{varPct(g.dato.media, 1)}</b>
              </span>
            )}
            {celdas.map((c) => {
              const i = c.dato;
              const v = varDe(i, horizonte);
              const lado = Math.min(c.w, c.h);
              const fs = Math.max(raiz * 0.62, Math.min(raiz * 1.7, lado / 3.6));
              const verTk = c.w > raiz * 2.2 && c.h > raiz * 1.3;
              const verVar = c.h > fs * 2.6 && c.w > raiz * 3;
              return (
                <button
                  key={i.ticker}
                  className={`celda ${i.ticker === activo ? 'activa' : ''}`}
                  style={{ left: c.x, top: c.y, width: c.w, height: c.h, background: colorVariacion(v, tope), fontSize: fs }}
                  onClick={() => navegar('ficha', i.ticker)}
                  aria-label={`${i.ticker} ${varPct(v)}`}
                  title={`${i.ticker} · ${i.nombre}\n${capaTxt(i.capa)} · ${i.anillo}\n${nivel(i.precio, u.unidadPrecio)} · ${horizonte} ${varPct(v)} · liquidez ${i.liquidez}`}
                >
                  {verTk && <b>{i.ticker}</b>}
                  {verVar && <small>{varPct(v, 1)}</small>}
                </button>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}

export function EscalaColor({ tope = 3 }: { tope?: number }) {
  return (
    <span className="escala-color" aria-label="Escala de color de la variación">
      {[-1, -2 / 3, -1 / 3, 0, 1 / 3, 2 / 3, 1].map((k) => {
        const v = Math.round(k * tope * 10) / 10;
        return (
          <span key={k} style={{ display: 'inline-flex', flexDirection: 'column', alignItems: 'center' }}>
            <i style={{ background: colorVariacion(v, tope) }} />
            {v > 0 ? `+${v}` : v}
          </span>
        );
      })}
      <span>%</span>
    </span>
  );
}

export function citasMapa(u: Universo, filtro: FiltroMapa, horizonte: Horizonte = '1d') {
  const lista = instrumentosMapa(u, filtro);
  const v = (i: Instrumento) => varDe(i, horizonte) ?? 0;
  const suben = lista.filter((i) => v(i) > 0).length;
  const top = [...lista].sort((a, b) => v(b) - v(a));
  const campo = horizonte === '1d' ? 'variacionPct' : `variaciones.${horizonte}`;
  const real = !u.meta.simulado;
  const fuerte = top[0];
  const debil = top.at(-1);
  return [
    { etiqueta: 'Celdas en el mapa', valor: String(lista.length), origen: `${u.meta.origen} · instrumentos con precio${filtro === 'nucleo' ? ' del anillo núcleo' : ''}` },
    { etiqueta: `Suben / bajan (${horizonte})`, valor: `${suben} / ${lista.length - suben}`, origen: `${u.meta.origen} · ${campo} (${real ? `REAL, cierre ${u.sesion}` : 'SINTÉTICO'})` },
    { etiqueta: 'Más fuerte / más débil', valor: `${fuerte?.ticker} ${varPct(fuerte ? varDe(fuerte, horizonte) : null)} · ${debil?.ticker} ${varPct(debil ? varDe(debil, horizonte) : null)}`, origen: `${u.meta.origen} · ${campo}` },
    { etiqueta: 'Tamaño de celda', valor: '√ liquidez diaria aprox.', origen: real ? 'promedio de 20 sesiones de cierre × volumen, en rangos (exportador)' : 'docs/universo-ia-v0.csv · liquidez_aprox_usd_dia (punto medio del rango)' },
  ];
}

export default function MapaCalor() {
  const universo = useDatos((c) => c.universo());
  return <Carga estado={universo}>{(u) => <Vista u={u} />}</Carga>;
}

function Vista({ u }: { u: Universo }) {
  const [filtro, setFiltro] = useState<FiltroMapa>('nucleo');
  const [tamano, setTamano] = useState<TamanoMapa>('liquidez');
  const [horizonte, setHorizonte] = useState<Horizonte>('1d');
  useCitas(citasMapa(u, filtro, horizonte));
  return (
    <>
      <TituloVista titulo="Mapa de calor">
        <ChipSimulado meta={u.meta} />
        <span className="sub">{u.meta.simulado ? `sesión ${u.sesion}` : `al cierre del ${u.sesion}`} · tamaño = liquidez · color = variación ({horizonte})</span>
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
        <SelectorHorizonte u={u} valor={horizonte} cambiar={setHorizonte} />
        <EscalaColor tope={TOPE_HORIZONTE[horizonte]} />
        <span className="tenue">clic en una celda → ficha de la empresa</span>
      </div>
      <Caja titulo={`Cadena de la IA por capa · ${instrumentosMapa(u, filtro).length} instrumentos`} sinRelleno>
        <MapaCalorCuerpo u={u} filtro={filtro} tamano={tamano} horizonte={horizonte} />
      </Caja>
      <p className="nota">{u.meta.nota}</p>
    </>
  );
}
