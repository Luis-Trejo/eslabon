import { useMemo, useState } from 'react';
import { useCitas, useDatos, useNavegar, useTicker } from '../contexto';
import { Caja, Carga, ChipSimulado, Estatus, TituloVista } from '../componentes/comunes';
import type { EventosDia, Grafo as TGrafo, Instrumento, Universo } from '../datos/tipos';
import { capaTxt, claseSigno, varPct } from '../lib/formato';
import { GRUPOS } from '../lib/visual';
import { GrafoCadena, type Seleccion } from '../vistas/GrafoCadena';

export default function Grafo() {
  const grafo = useDatos((c) => c.grafo());
  const universo = useDatos((c) => c.universo());
  const eventos = useDatos((c) => c.eventos());
  return <Carga estado={grafo}>{(g) => <Vista g={g} u={universo.datos} ev={eventos.datos} />}</Carga>;
}

function Vista({ g, u, ev }: { g: TGrafo; u: Universo | null; ev: EventosDia | null }) {
  const [, setTicker] = useTicker();
  const navegar = useNavegar();
  const [corte, setCorte] = useState('2026-10-21');
  const [soloE, setSoloE] = useState(false);
  const [tipo, setTipo] = useState('todos');
  const [eventoId, setEventoId] = useState('');
  const [sel, setSel] = useState<Seleccion>({});

  const porTicker = useMemo(() => new Map<string, Instrumento>((u?.instrumentos ?? []).map((i) => [i.ticker, i])), [u]);
  const tipos = useMemo(() => [...new Set(g.aristas.map((a) => a.tipo))].sort(), [g]);
  const visibles = useMemo(
    () => g.aristas.filter((a) => a.fecha <= corte && (!soloE || a.etiqueta.startsWith('E')) && (tipo === 'todos' || a.tipo === tipo)),
    [g, corte, soloE, tipo],
  );
  const evento = ev?.eventos.find((e) => e.id === eventoId) ?? null;
  const nodosVisibles = new Set(visibles.flatMap((a) => [a.origen, a.destino]));
  const pegados = [...nodosVisibles].filter((id) => Math.abs(porTicker.get(id)?.variacionPct ?? 0) >= 3);

  const seleccionar = (s: Seleccion) => {
    setSel(s);
    if (s.nodo) {
      setEventoId('');
      if (porTicker.get(s.nodo)?.precio != null) setTicker(s.nodo);
    }
  };

  const aristaSel = sel.arista ? g.aristas.find((a) => a.id === sel.arista) : undefined;
  const nodoSel = sel.nodo ? g.nodos.find((n) => n.id === sel.nodo) : undefined;
  const aristasNodo = nodoSel ? visibles.filter((a) => a.origen === nodoSel.id || a.destino === nodoSel.id) : [];
  const nE = visibles.filter((a) => a.etiqueta.startsWith('E')).length;

  useCitas([
    { etiqueta: 'Aristas visibles', valor: `${visibles.length} de ${g.aristas.length}`, origen: `${g.meta.origen} · aristas[] con fecha ≤ ${corte} (investigacion/12 §C.3)` },
    { etiqueta: 'Con documento oficial (E)', valor: String(nE), origen: `${g.meta.origen} · aristas[].etiqueta empieza con "E"` },
    { etiqueta: 'Nodos donde "pegó" hoy (|var| ≥ 3 %)', valor: pegados.join(', ') || 'ninguno', origen: `${u?.meta.origen ?? 'universo'} · variacionPct (${!u || u.meta.simulado ? 'SINTÉTICO' : `REAL, cierre ${u.sesion}`})` },
    ...(nodoSel ? [{ etiqueta: `Cadena de ${nodoSel.id}`, valor: `${visibles.filter((a) => a.destino === nodoSel.id).length} proveedores directos · ${visibles.filter((a) => a.origen === nodoSel.id).length} clientes directos`, origen: 'aristas visibles (predecesores = aguas arriba, sucesores = aguas abajo)' }] : []),
    ...(evento ? [{ etiqueta: 'Evento resaltado', valor: evento.titulo, origen: `eventos · ${evento.id} (SIMULADO)` }] : []),
    ...(aristaSel ? [{ etiqueta: `Arista fila ${aristaSel.fila}`, valor: `${aristaSel.origen} → ${aristaSel.destino}`, origen: `investigacion/12 §C.3 fila ${aristaSel.fila}, fuente ${aristaSel.fuente}` }] : []),
  ]);

  return (
    <>
      <TituloVista titulo="Grafo de la cadena">
        <ChipSimulado meta={g.meta} />
        <span className="sub">columnas por capa · la flecha va de quien vende a quien compra</span>
      </TituloVista>
      <div className="filtros">
        <label>
          ¿qué se sabía al día?{' '}
          <input type="date" value={corte} min="2024-01-01" max="2026-10-21" onChange={(e) => e.target.value && setCorte(e.target.value)} aria-label="Fecha de corte del grafo" />
        </label>
        <label>
          tipo{' '}
          <select value={tipo} onChange={(e) => setTipo(e.target.value)}>
            <option value="todos">todos</option>
            {tipos.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </label>
        <label>
          propagación del evento{' '}
          <select value={eventoId} onChange={(e) => { setEventoId(e.target.value); setSel({}); }} aria-label="Evento a resaltar">
            <option value="">ninguno</option>
            {ev?.eventos.map((e) => <option key={e.id} value={e.id}>{e.sesion} · {e.ticker}</option>)}
          </select>
        </label>
        <label><input type="checkbox" checked={soloE} onChange={(e) => setSoloE(e.target.checked)} /> solo con documento oficial (E)</label>
      </div>
      <div className="rejilla">
        <Caja titulo={`Grafo · ${nodosVisibles.size} nodos · ${visibles.length} aristas`} clase="c9" sinRelleno>
          <GrafoCadena g={g} porTicker={porTicker} aristas={visibles} seleccion={sel} alSeleccionar={seleccionar} evento={evento} />
          <div className="leyenda">
            {GRUPOS.map((gr) => <span key={gr.id}><i className="punto" style={{ background: gr.color }} />{gr.txt}</span>)}
            <span><i style={{ background: '#38bdf8' }} />aguas arriba (proveedores)</span>
            <span><i style={{ background: '#38e8d0' }} />aguas abajo (clientes)</span>
            <span><i style={{ background: '#f5b544' }} />propagación / |var| ≥ 3 %</span>
            <span className="tenue">punteada = NV · cuadro = no cotiza · rueda = zoom · arrastra = mover</span>
          </div>
        </Caja>
        <div className="c3 pila">
          <Caja titulo="Detalle" clase="detalle">
            {aristaSel ? (
              <dl>
                <dt>arista</dt><dd><b>{aristaSel.origen} → {aristaSel.destino}</b></dd>
                <dt>tipo</dt><dd>{aristaSel.tipoTexto}</dd>
                <dt>qué es</dt><dd>{aristaSel.que}</dd>
                <dt>anuncio</dt><dd>{aristaSel.anuncio}{aristaSel.fechaAprox && <span className="tenue"> (fecha aprox. {aristaSel.fecha})</span>}</dd>
                <dt>evidencia</dt><dd><Estatus tono={aristaSel.etiqueta.startsWith('E') ? 'bien' : 'aviso'}>{aristaSel.etiqueta}</Estatus> {aristaSel.fuente}</dd>
                <dt>origen</dt><dd className="tenue">investigacion/12 §C.3, fila {aristaSel.fila}</dd>
              </dl>
            ) : nodoSel ? (
              <>
                <dl>
                  <dt>nodo</dt><dd><b>{nodoSel.etiqueta}</b>{porTicker.get(nodoSel.id)?.precio != null && <> · <button className="vinculo" onClick={() => navegar('ficha', nodoSel.id)}>ver ficha</button></>}</dd>
                  <dt>capa</dt><dd>{capaTxt(nodoSel.capa)}</dd>
                  <dt>anillo</dt><dd>{nodoSel.anillo}</dd>
                  <dt>var. día</dt><dd className={claseSigno(porTicker.get(nodoSel.id)?.variacionPct)}>{varPct(porTicker.get(nodoSel.id)?.variacionPct ?? null)}</dd>
                </dl>
                <table className="t" style={{ marginTop: '0.6rem' }}>
                  <thead><tr><th>#</th><th>Arista</th><th>Tipo</th><th>Ev.</th></tr></thead>
                  <tbody>
                    {aristasNodo.map((a) => (
                      <tr key={a.id} onClick={() => setSel({ nodo: sel.nodo, arista: a.id })} style={{ cursor: 'pointer' }}>
                        <td className="tenue">{a.fila}</td><td>{a.origen} → {a.destino}</td><td>{a.tipoTexto}</td><td>{a.etiqueta.startsWith('E') ? 'E' : 'NV'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            ) : evento ? (
              <>
                <p style={{ marginTop: 0 }}><b>{evento.titulo}</b></p>
                <ul className="lista-mini">
                  {evento.reacciones.map((r) => <li key={r.ticker}><b>{r.ticker}</b> <span className={claseSigno(r.variacionPct)}>{varPct(r.variacionPct)}</span> <span className="tenue">{r.relacion}</span></li>)}
                </ul>
              </>
            ) : (
              <p className="tenue">Toca un nodo (resalta su cadena arriba y abajo), una arista, o elige un evento para ver su propagación.</p>
            )}
          </Caja>
          <Caja titulo="Aristas visibles" sinRelleno>
            <div className="scroll" style={{ maxHeight: '24rem' }}>
              <table className="t">
                <thead><tr><th>#</th><th>Origen → destino</th><th>Fecha</th><th>Ev.</th></tr></thead>
                <tbody>
                  {[...visibles].sort((a, b) => b.fecha.localeCompare(a.fecha)).map((a) => (
                    <tr key={a.id} className={a.id === sel.arista ? 'sel' : ''} onClick={() => setSel({ arista: a.id })} style={{ cursor: 'pointer' }} title={a.que}>
                      <td className="tenue">{a.fila}</td><td>{a.origen} → {a.destino}</td><td className="tenue">{a.fecha}</td><td>{a.etiqueta.startsWith('E') ? 'E' : 'NV'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Caja>
        </div>
      </div>
      <p className="nota">{g.meta.nota} Las aristas curadas tienen tope de ~40 (FUNCIONAL §6.5); al arrancar solo se curan las que usan H-IA1 y H-IA5.</p>
    </>
  );
}
