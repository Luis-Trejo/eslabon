import { useMemo, useState } from 'react';
import { useCitas, useDatos, useNavegar, useTicker } from '../contexto';
import { Caja, Carga, ChipSimulado, TituloVista } from '../componentes/comunes';
import { MiniGrafica } from '../componentes/graficas';
import type { SerieVelas, Universo } from '../datos/tipos';
import { capaTxt, claseSigno, nivel, varPct, veces } from '../lib/formato';
import { rango52, variacionN, volumenRelativo } from '../lib/series';
import { datoVivo, EtiquetaVivo, horaEt, useVivo } from '../vivo/contextoVivo';

export const CLAVE_VIGILANCIA = 'eslabon.vigilancia.v1';
export const VIGILANCIA_INICIAL = ['NVDA', 'TSM', 'SMH', 'AVGO', 'MU', 'CEG', 'VST', 'VRT', 'ETN', 'ANET', 'CRWV', 'SMCI', 'SPY'];

function leerLista(): string[] {
  try {
    const x: unknown = JSON.parse(globalThis.localStorage?.getItem(CLAVE_VIGILANCIA) ?? 'null');
    return Array.isArray(x) && x.every((t) => typeof t === 'string') ? (x as string[]) : VIGILANCIA_INICIAL;
  } catch {
    return VIGILANCIA_INICIAL;
  }
}

export function useListaVigilancia(): [string[], (l: string[]) => void] {
  const [lista, setLista] = useState(leerLista);
  const guardar = (l: string[]) => {
    setLista(l);
    try {
      globalThis.localStorage?.setItem(CLAVE_VIGILANCIA, JSON.stringify(l));
    } catch {
      /* sin almacenamiento */
    }
  };
  return [lista, guardar];
}

export function useSeries(tickers: string[]) {
  return useDatos((c) => Promise.all(tickers.map((t) => c.velas(t).catch(() => null))), [tickers.join(',')]);
}

/** Lista de vigilancia con mini-gráficas (60 sesiones), nivel, variación del día y volumen relativo. */
export function ListaVigilancia({ tickers, series, u, quitar, compacta = false }: {
  tickers: string[]; series: (SerieVelas | null)[]; u: Universo; quitar?: (t: string) => void; compacta?: boolean;
}) {
  const [activo] = useTicker();
  const navegar = useNavegar();
  const vivo = useVivo();
  const porT = new Map(u.instrumentos.map((i) => [i.ticker, i]));
  return (
    <div className="vigilancia" role="list" aria-label="Lista de vigilancia">
      {tickers.map((t, k) => {
        const s = series[k];
        const i = porT.get(t);
        const velas = s?.velas ?? [];
        const vrel = volumenRelativo(velas);
        // En vivo (relay + mercado abierto) se superponen nivel y % del día; si no, el cierre tal cual.
        const d = datoVivo(vivo, u, i);
        const precio = d ? d.precio : i?.precio;
        const variacion = d ? d.variacionPct : i?.variacionPct;
        return (
          <div
            key={t}
            role="listitem"
            className={`vig-fila ${t === activo ? 'activa' : ''}`}
            onClick={() => navegar('ficha', t)}
            title={`${t} · ${i?.nombre ?? ''} · ${i ? capaTxt(i.capa) : ''}`}
            style={compacta ? undefined : { gridTemplateColumns: '5rem 1fr 7rem 5.5rem 5rem 6rem auto' }}
          >
            <b>{t}</b>
            <MiniGrafica valores={velas.slice(-60).map((v) => v.c)} />
            <span className={d ? 'num vivo' : 'num'} title={d ? `en vivo (IEX) · ${horaEt(d.t)}` : undefined}>{nivel(precio, s?.unidad ?? u.unidadPrecio)}</span>
            <span className={`num ${claseSigno(variacion)}`}>{varPct(variacion)}</span>
            {!compacta && <span className={`num ${claseSigno(variacionN(velas, 20))}`}>{varPct(variacionN(velas, 20), 1)}</span>}
            {!compacta && <span className="num seg">{veces(vrel)} vol</span>}
            {!compacta && quitar && (
              <button className="btn chico" onClick={(e) => { e.stopPropagation(); quitar(t); }} aria-label={`Quitar ${t} de la lista`}>quitar</button>
            )}
          </div>
        );
      })}
    </div>
  );
}

export default function Vigilancia() {
  const universo = useDatos((c) => c.universo());
  return <Carga estado={universo}>{(u) => <Vista u={u} />}</Carga>;
}

function Vista({ u }: { u: Universo }) {
  const [lista, setLista] = useListaVigilancia();
  const [nuevo, setNuevo] = useState('');
  const series = useSeries(lista);
  const disponibles = useMemo(() => u.instrumentos.filter((i) => i.precio != null && !lista.includes(i.ticker)).map((i) => i.ticker).sort(), [u, lista]);
  const s = series.datos ?? [];
  const extremos = lista
    .map((t, k) => ({ t, r: rango52(s[k]?.velas ?? []) }))
    .filter((x) => x.r && (x.r.posicion > 0.95 || x.r.posicion < 0.05));
  useCitas([
    { etiqueta: 'Tickers vigilados', valor: String(lista.length), origen: `localStorage · ${CLAVE_VIGILANCIA}` },
    { etiqueta: 'En extremo de 52 semanas', valor: extremos.map((x) => x.t).join(', ') || 'ninguno', origen: `${u.meta.origen} · velas · rango52 (posición > 95 % o < 5 %)` },
    { etiqueta: 'Mini-gráfica', valor: 'últimas 60 sesiones', origen: u.meta.simulado ? 'mock/velas/*.json · cierres (SINTÉTICOS, índice base 100)' : `datos/velas/*.json · cierres REALES en USD al ${u.sesion}` },
  ]);
  return (
    <>
      <TituloVista titulo="Vigilancia">
        <ChipSimulado meta={u.meta} />
        <EtiquetaVivo u={u} />
        <span className="sub">tu lista · mini-gráfica 60 sesiones · variación día y 20 d · volumen vs promedio</span>
      </TituloVista>
      <div className="filtros">
        <label>
          agregar{' '}
          <select value={nuevo} onChange={(e) => setNuevo(e.target.value)} aria-label="Ticker a agregar">
            <option value="">—</option>
            {disponibles.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </label>
        <button className="btn primario" disabled={!nuevo} onClick={() => { setLista([...lista, nuevo]); setNuevo(''); }}>Agregar a la lista</button>
        <button className="btn" onClick={() => setLista(VIGILANCIA_INICIAL)}>Lista inicial</button>
        <span className="tenue">se guarda en este navegador</span>
      </div>
      <Caja titulo={`Lista de vigilancia · ${lista.length}`}>
        <div className="vig-fila" style={{ gridTemplateColumns: '5rem 1fr 7rem 5.5rem 5rem 6rem auto', background: 'none', cursor: 'default', color: 'var(--tenue)', fontSize: '0.72rem', letterSpacing: '0.12em' }}>
          <span>TICKER</span><span>60 SESIONES</span><span className="num">NIVEL</span><span className="num">DÍA</span><span className="num">20 D</span><span className="num">VOLUMEN</span><span />
        </div>
        <Carga estado={series}>{(sv) => <ListaVigilancia tickers={lista} series={sv} u={u} quitar={(t) => setLista(lista.filter((x) => x !== t))} />}</Carga>
      </Caja>
    </>
  );
}
