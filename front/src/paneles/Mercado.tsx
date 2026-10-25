import { useMemo, useState } from 'react';
import { useCitas, useDatos, useNavegar, useTicker } from '../contexto';
import { Caja, Carga, ChipSimulado, Estatus, TituloVista } from '../componentes/comunes';
import { GraficaVelas } from '../componentes/graficas';
import type { Anillo, Instrumento, Universo } from '../datos/tipos';
import { capaTxt, claseSigno, nivel, unidadTxt, varPct } from '../lib/formato';

const ANILLOS: { id: Anillo | 'todos'; txt: string }[] = [
  { id: 'todos', txt: 'Todos' },
  { id: 'nucleo', txt: 'Núcleo (opera)' },
  { id: 'periferia', txt: 'Periferia (observa)' },
  { id: 'contexto', txt: 'Contexto (control)' },
];

type Orden = 'capa' | 'var' | 'ticker';

export default function Mercado() {
  const universo = useDatos((c) => c.universo());
  return <Carga estado={universo}>{(u) => <Vista u={u} />}</Carga>;
}

function Vista({ u }: { u: Universo }) {
  const [anillo, setAnillo] = useState<Anillo | 'todos'>('nucleo');
  const [capa, setCapa] = useState('todas');
  const [texto, setTexto] = useState('');
  const [orden, setOrden] = useState<Orden>('capa');
  const [sel, setSel] = useTicker();
  const navegar = useNavegar();

  const capas = useMemo(() => [...new Set(u.instrumentos.map((i) => i.capa))].sort(), [u]);
  const filtrados = useMemo(() => {
    const q = texto.trim().toUpperCase();
    const l = u.instrumentos.filter(
      (i) =>
        (anillo === 'todos' || i.anillo === anillo) &&
        (capa === 'todas' || i.capa === capa) &&
        (!q || i.ticker.includes(q) || i.nombre.toUpperCase().includes(q)),
    );
    const cmp: Record<Orden, (a: Instrumento, b: Instrumento) => number> = {
      capa: (a, b) => a.capa.localeCompare(b.capa) || a.ticker.localeCompare(b.ticker),
      var: (a, b) => (b.variacionPct ?? -999) - (a.variacionPct ?? -999),
      ticker: (a, b) => a.ticker.localeCompare(b.ticker),
    };
    return l.sort(cmp[orden]);
  }, [u, anillo, capa, texto, orden]);

  const porCapa = useMemo(() => {
    const m = new Map<string, { n: number; suma: number; sube: number }>();
    for (const i of u.instrumentos) {
      if (i.variacionPct == null || i.anillo === 'contexto') continue;
      const x = m.get(i.capa) ?? { n: 0, suma: 0, sube: 0 };
      x.n++;
      x.suma += i.variacionPct;
      if (i.variacionPct > 0) x.sube++;
      m.set(i.capa, x);
    }
    return [...m.entries()].map(([c, x]) => ({ capa: c, n: x.n, media: x.suma / x.n, sube: x.sube })).sort((a, b) => b.media - a.media);
  }, [u]);

  const conteo = (a: Anillo) => u.instrumentos.filter((i) => i.anillo === a).length;
  const instSel = u.instrumentos.find((i) => i.ticker === sel);
  const velas = useDatos((c) => c.velas(sel), [sel]);

  useCitas([
    { etiqueta: 'Instrumentos en universo', valor: String(u.instrumentos.length), origen: `${u.meta.origen} · instrumentos.length` },
    { etiqueta: 'Núcleo / periferia / contexto', valor: `${conteo('nucleo')} / ${conteo('periferia')} / ${conteo('contexto')}`, origen: `${u.meta.origen} · instrumentos[].anillo (FUNCIONAL §6.5)` },
    ...(instSel
      ? [
          { etiqueta: `Nivel ${sel}`, valor: nivel(instSel.precio, u.unidadPrecio), origen: `${u.meta.origen} · ${sel}.precio = último cierre de su archivo de velas (${unidadTxt(u.unidadPrecio)})` },
          { etiqueta: `Variación ${sel}`, valor: varPct(instSel.variacionPct), origen: `(cierre ${u.sesion} − cierre previo) / cierre previo, ${velas.datos?.meta.origen ?? 'velas'}` },
        ]
      : []),
  ]);

  return (
    <>
      <TituloVista titulo="Mercado"><ChipSimulado meta={u.meta} /><span className="sub">{u.meta.simulado ? `sesión ${u.sesion}` : `al cierre del ${u.sesion} (no es tiempo real)`} · niveles en {unidadTxt(u.unidadPrecio)}</span></TituloVista>
      <div className="filtros">
        <div className="seg-btn" role="group" aria-label="Anillo">
          {ANILLOS.map((a) => (
            <button key={a.id} aria-pressed={anillo === a.id} onClick={() => setAnillo(a.id)}>
              {a.txt} {a.id !== 'todos' && <span className="tenue">{conteo(a.id)}</span>}
            </button>
          ))}
        </div>
        <label>
          capa{' '}
          <select value={capa} onChange={(e) => setCapa(e.target.value)}>
            <option value="todas">todas</option>
            {capas.map((c) => <option key={c} value={c}>{capaTxt(c)}</option>)}
          </select>
        </label>
        <input type="search" placeholder="ticker o nombre" value={texto} onChange={(e) => setTexto(e.target.value)} aria-label="Buscar instrumento" />
        <label>
          orden{' '}
          <select value={orden} onChange={(e) => setOrden(e.target.value as Orden)}>
            <option value="capa">capa</option>
            <option value="var">variación</option>
            <option value="ticker">ticker</option>
          </select>
        </label>
      </div>
      <div className="rejilla">
        <Caja titulo={`Universo · ${filtrados.length}`} clase="c5" sinRelleno>
          <div className="scroll" style={{ maxHeight: '46rem' }}>
            <table className="t">
              <thead>
                <tr><th>Ticker</th><th>Capa</th><th>Pri</th><th className="num">Nivel</th><th className="num">Var. día</th><th>SIC</th></tr>
              </thead>
              <tbody>
                {filtrados.map((i) => (
                  <tr key={i.ticker} className={i.ticker === sel ? 'sel' : ''} onClick={() => i.precio != null && setSel(i.ticker)} style={{ cursor: i.precio != null ? 'pointer' : 'default' }} title={`${i.nombre} — ${i.nota}`}>
                    <td><b>{i.ticker}</b></td>
                    <td className="seg">{capaTxt(i.capa)}</td>
                    <td className="tenue">{i.prioridad}</td>
                    <td className="num">{nivel(i.precio, u.unidadPrecio)}</td>
                    <td className={`num ${claseSigno(i.variacionPct)}`}>{varPct(i.variacionPct)}</td>
                    <td className="tenue">{i.sicMx}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Caja>
        <div className="c7" style={{ display: 'grid', gap: '0.9rem', alignContent: 'start' }}>
          <Caja
            titulo={instSel ? `${instSel.ticker} · ${instSel.nombre}` : sel}
            extra={instSel && (
              <span style={{ display: 'flex', gap: '0.4rem' }}>
                <Estatus tono={instSel.anillo === 'nucleo' ? 'bien' : instSel.anillo === 'contexto' ? 'neutro' : 'aviso'}>{instSel.anillo}</Estatus>
                <ChipSimulado meta={velas.datos?.meta} />
                <button className="btn chico primario" onClick={() => navegar('ficha', sel)}>ver ficha</button>
              </span>
            )}
            sinRelleno
          >
            <Carga estado={velas}>{(s) => <GraficaVelas velas={s.velas} titulo={s.ticker} unidad={s.unidad} />}</Carga>
            {instSel && <p className="nota" style={{ padding: '0 0.9rem 0.6rem' }}>{capaTxt(instSel.capa)} · {instSel.prioridad} · liquidez {instSel.liquidez} · {instSel.nota}</p>}
          </Caja>
          <Caja titulo="Variación media por capa (sin contexto)" sinRelleno>
            <div className="scroll" style={{ maxHeight: '20rem' }}>
              <table className="t">
                <thead><tr><th>Capa</th><th className="num">N</th><th className="num">Suben</th><th className="num">Var. media</th></tr></thead>
                <tbody>
                  {porCapa.map((c) => (
                    <tr key={c.capa} onClick={() => setCapa(c.capa)} style={{ cursor: 'pointer' }}>
                      <td>{capaTxt(c.capa)}</td><td className="num">{c.n}</td><td className="num">{c.sube}</td>
                      <td className={`num ${claseSigno(c.media)}`}>{varPct(c.media)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Caja>
        </div>
      </div>
      <p className="nota">{u.meta.nota}</p>
    </>
  );
}
