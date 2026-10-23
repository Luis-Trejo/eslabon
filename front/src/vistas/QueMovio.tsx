import { useMemo, useState } from 'react';
import { useCitas, useDatos, useNavegar, useTicker } from '../contexto';
import { Caja, Carga, ChipSimulado, TituloVista } from '../componentes/comunes';
import type { EventoMercado, EventosDia, Grafo, Instrumento } from '../datos/tipos';
import { capaTxt, claseSigno, fechaHoraEt, varPct } from '../lib/formato';
import { GrafoCadena } from './GrafoCadena';

/** Tarjeta de evento con su cadena de reacción (origen → contrapartes → misma capa). */
export function TarjetaEvento({ e, activo, alElegir, compacta = false }: { e: EventoMercado; activo: boolean; alElegir: () => void; compacta?: boolean }) {
  const navegar = useNavegar();
  const origen = e.reacciones.find((r) => r.ticker === e.ticker);
  const resto = e.reacciones.filter((r) => r.ticker !== e.ticker);
  return (
    <div className={`evento ${activo ? 'activo' : ''}`} onClick={alElegir}>
      <div className="t-ev">
        <span><b>{e.ticker}</b> <span className="seg">{e.titulo}</span></span>
        <span className="tenue" style={{ whiteSpace: 'nowrap', fontFamily: 'var(--mono)', fontSize: '0.75rem' }}>{fechaHoraEt(e.publicado).slice(5)}</span>
      </div>
      <div className="cadena">
        <span className="nodo-c origen" onClick={(x) => { x.stopPropagation(); navegar('ficha', e.ticker); }}>
          {e.ticker} <b className={claseSigno(origen?.variacionPct)}>{varPct(origen?.variacionPct, 1)}</b>
        </span>
        {resto.length > 0 && <span className="flecha">→</span>}
        {resto.slice(0, compacta ? 5 : 20).map((r) => (
          <span key={r.ticker} className="nodo-c" title={r.relacion} onClick={(x) => { x.stopPropagation(); navegar('ficha', r.ticker); }}>
            {r.ticker} <b className={claseSigno(r.variacionPct)}>{varPct(r.variacionPct, 1)}</b>
          </span>
        ))}
        {compacta && resto.length > 5 && <span className="tenue">+{resto.length - 5}</span>}
      </div>
      {!compacta && e.rezagados.length > 0 && (
        <div className="cadena">
          <span className="tenue" style={{ fontSize: '0.78rem' }}>no se movieron (¿tarde o nunca?):</span>
          {e.rezagados.map((r) => (
            <span key={r.ticker} className="nodo-c" onClick={(x) => { x.stopPropagation(); navegar('ficha', r.ticker); }}>{r.ticker} <span className="tenue">{varPct(r.variacionPct, 1)}</span></span>
          ))}
        </div>
      )}
    </div>
  );
}

export function eventosDeHoy(ev: EventosDia) {
  return ev.eventos.filter((e) => e.sesion === ev.sesion);
}

export function citasQueMovio(ev: EventosDia, e: EventoMercado | null) {
  const hoy = eventosDeHoy(ev);
  return [
    { etiqueta: 'Eventos del día', valor: String(hoy.length), origen: `${ev.meta.origen} · eventos[] con sesion = ${ev.sesion} (INVENTADOS)` },
    ...(e
      ? [
          { etiqueta: `Reacción de ${e.ticker}`, valor: varPct(e.reacciones.find((r) => r.ticker === e.ticker)?.variacionPct), origen: `mock/velas/${e.ticker}.json · cierre ${e.sesion} vs previo` },
          { etiqueta: 'Empresas que reaccionaron', valor: String(e.reacciones.length - 1), origen: `${ev.meta.origen} · ${e.id}.reacciones (aristas de investigacion/12 + misma capa)` },
          { etiqueta: 'Rezagados (|var| < 0.8 %)', valor: e.rezagados.map((r) => r.ticker).join(', ') || 'ninguno', origen: `${ev.meta.origen} · ${e.id}.rezagados` },
        ]
      : []),
  ];
}

export default function QueMovio() {
  const ev = useDatos((c) => c.eventos());
  const g = useDatos((c) => c.grafo());
  const u = useDatos((c) => c.universo());
  return <Carga estado={ev}>{(d) => <Vista ev={d} g={g.datos} inst={u.datos?.instrumentos ?? []} />}</Carga>;
}

function Vista({ ev, g, inst }: { ev: EventosDia; g: Grafo | null; inst: Instrumento[] }) {
  const [, setTicker] = useTicker();
  const [id, setId] = useState(ev.eventos[0]?.id ?? '');
  const e = ev.eventos.find((x) => x.id === id) ?? null;
  const porTicker = useMemo(() => new Map(inst.map((i) => [i.ticker, i])), [inst]);
  const aristas = useMemo(() => (g ? g.aristas.filter((a) => a.fecha <= ev.sesion) : []), [g, ev.sesion]);
  const hoy = eventosDeHoy(ev);
  const previos = ev.eventos.filter((x) => x.sesion !== ev.sesion);
  useCitas(citasQueMovio(ev, e));
  const elegir = (x: EventoMercado) => { setId(x.id); setTicker(x.ticker); };
  return (
    <>
      <TituloVista titulo="Qué movió hoy">
        <ChipSimulado meta={ev.meta} />
        <span className="sub">sesión {ev.sesion} · evento → quién reaccionó → por qué camino</span>
      </TituloVista>
      <div className="rejilla">
        <div className="c5 pila">
          <Caja titulo={`Eventos de hoy · ${hoy.length}`}>
            {hoy.map((x) => <TarjetaEvento key={x.id} e={x} activo={x.id === id} alElegir={() => elegir(x)} />)}
          </Caja>
          <Caja titulo="Días previos">
            {previos.map((x) => <TarjetaEvento key={x.id} e={x} activo={x.id === id} alElegir={() => elegir(x)} compacta />)}
          </Caja>
        </div>
        <div className="c7 pila">
          <Caja titulo={e ? `Propagación en el grafo · ${e.ticker}` : 'Propagación en el grafo'} sinRelleno>
            {g ? <GrafoCadena g={g} porTicker={porTicker} aristas={aristas} seleccion={{}} alSeleccionar={() => undefined} evento={e} /> : <div className="cargando">cargando grafo…</div>}
            <p className="nota" style={{ padding: '0 0.9rem 0.6rem' }}>
              Ámbar = origen y aristas por donde viajó; verde/rojo = reaccionó subiendo/bajando. Si el origen no está en el grafo curado (p. ej. TSM), la
              reacción viaja "por la capa" y no se dibuja arista: eso es justo lo que el grafo todavía no sabe.
            </p>
          </Caja>
          {e && (
            <Caja titulo="Reacciones">
              <table className="t">
                <thead><tr><th>Ticker</th><th>Capa</th><th className="num">Var. día</th><th>Por qué camino</th></tr></thead>
                <tbody>
                  {e.reacciones.map((r) => (
                    <tr key={r.ticker}><td><b>{r.ticker}</b></td><td className="seg">{capaTxt(r.capa)}</td><td className={`num ${claseSigno(r.variacionPct)}`}>{varPct(r.variacionPct)}</td><td className="seg">{r.relacion}</td></tr>
                  ))}
                </tbody>
              </table>
            </Caja>
          )}
        </div>
      </div>
      <p className="nota">{ev.meta.nota}</p>
    </>
  );
}
