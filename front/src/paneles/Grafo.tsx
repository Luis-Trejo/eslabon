import { useEffect, useMemo, useRef, useState } from 'react';
import cytoscape, { type Core } from 'cytoscape';
import { useCitas, useDatos } from '../contexto';
import { Caja, Carga, ChipSimulado, Estatus } from '../componentes/comunes';
import type { AristaGrafo, Grafo as TGrafo, Instrumento, NodoGrafo, Universo } from '../datos/tipos';
import { capaTxt, claseSigno, varPct } from '../lib/formato';

// Grupos de color: máximo 7 (paleta categórica validada + "otros" en gris). La etiqueta del nodo siempre se ve.
const GRUPOS = [
  { id: 'nube', txt: 'Nube / hiperescaladores (L01)', color: '#3987e5', capas: ['L01_nube'] },
  { id: 'chips', txt: 'Chips: diseño, memoria, foundry, equipo (L02-L05)', color: '#d95926', capas: ['L02_diseno', 'L03_memoria', 'L04_foundry', 'L05_equipo'] },
  { id: 'redes', txt: 'Redes y servidores (L07-L08)', color: '#199e70', capas: ['L07_redes', 'L08_servidores'] },
  { id: 'energia', txt: 'Energía (L09)', color: '#c98500', capas: ['L09_energia'] },
  { id: 'infra', txt: 'Red eléctrica, enfriamiento, agua, REITs (L10-L13)', color: '#d55181', capas: ['L10_red_electrica', 'L11_enfriamiento', 'L12_agua', 'L13_reits'] },
  { id: 'privadas', txt: 'Laboratorios privados (OpenAI, Anthropic)', color: '#9085e9', capas: ['PRIVADA'] },
  { id: 'otros', txt: 'Otros / no cotiza / sin nombre', color: '#6b7580', capas: [] as string[] },
];
const grupoDe = (capa: string) => GRUPOS.find((g) => g.capas.includes(capa)) ?? GRUPOS[GRUPOS.length - 1];

export default function Grafo() {
  const grafo = useDatos((c) => c.grafo());
  const universo = useDatos((c) => c.universo());
  return <Carga estado={grafo}>{(g) => <Vista g={g} u={universo.datos} />}</Carga>;
}

function Vista({ g, u }: { g: TGrafo; u: Universo | null }) {
  const [corte, setCorte] = useState('2026-10-21');
  const [soloE, setSoloE] = useState(false);
  const [tipo, setTipo] = useState('todos');
  const [sel, setSel] = useState<{ nodo?: string; arista?: string }>({});
  const contenedor = useRef<HTMLDivElement>(null);
  const cyRef = useRef<Core | null>(null);

  const porTicker = useMemo(() => new Map<string, Instrumento>((u?.instrumentos ?? []).map((i) => [i.ticker, i])), [u]);
  const tipos = useMemo(() => [...new Set(g.aristas.map((a) => a.tipo))].sort(), [g]);
  const visibles = useMemo(
    () => g.aristas.filter((a) => a.fecha <= corte && (!soloE || a.etiqueta.startsWith('E')) && (tipo === 'todos' || a.tipo === tipo)),
    [g, corte, soloE, tipo],
  );
  const nodosVisibles = useMemo(() => {
    const ids = new Set(visibles.flatMap((a) => [a.origen, a.destino]));
    return g.nodos.filter((n) => ids.has(n.id));
  }, [g, visibles]);
  const pegados = nodosVisibles.filter((n) => Math.abs(porTicker.get(n.id)?.variacionPct ?? 0) >= 3);

  useEffect(() => {
    if (!contenedor.current) return;
    const cy = cytoscape({
      container: contenedor.current,
      elements: [
        ...nodosVisibles.map((n: NodoGrafo) => {
          const v = porTicker.get(n.id)?.variacionPct ?? null;
          return { data: { id: n.id, label: v == null ? n.etiqueta : `${n.etiqueta}\n${varPct(v, 1)}`, color: grupoDe(n.capa).color, pego: v != null && Math.abs(v) >= 3 ? 1 : 0 } };
        }),
        ...visibles.map((a: AristaGrafo) => ({ data: { id: a.id, source: a.origen, target: a.destino, nv: a.etiqueta.startsWith('E') ? 0 : 1, label: a.tipoTexto } })),
      ],
      style: [
        { selector: 'node', style: { 'background-color': 'data(color)', label: 'data(label)', color: '#d6dbe1', 'font-size': 9, 'font-family': 'Consolas, monospace', 'text-wrap': 'wrap', 'text-valign': 'bottom', 'text-margin-y': 3, width: 14, height: 14, 'border-width': 2, 'border-color': '#12151a' } },
        { selector: 'node[pego = 1]', style: { 'border-color': '#fab219', 'border-width': 3, width: 20, height: 20 } },
        { selector: 'edge', style: { width: 1.5, 'line-color': '#3a4552', 'target-arrow-color': '#3a4552', 'target-arrow-shape': 'triangle', 'arrow-scale': 0.8, 'curve-style': 'bezier' } },
        { selector: 'edge[nv = 1]', style: { 'line-style': 'dashed' } },
        { selector: ':selected', style: { 'line-color': '#3987e5', 'target-arrow-color': '#3987e5', 'border-color': '#fff', label: 'data(label)', 'font-size': 9, color: '#9cc6ff' } },
      ],
      layout: { name: 'cose', animate: false, randomize: false, nodeRepulsion: () => 9000, idealEdgeLength: () => 70, padding: 20 } as cytoscape.LayoutOptions,
      wheelSensitivity: 0.3,
      minZoom: 0.3,
      maxZoom: 3,
    });
    cy.on('tap', 'node', (e) => setSel({ nodo: e.target.id() }));
    cy.on('tap', 'edge', (e) => setSel({ arista: e.target.id() }));
    cy.on('tap', (e) => e.target === cy && setSel({}));
    cyRef.current = cy;
    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, [nodosVisibles, visibles, porTicker]);

  const aristaSel = sel.arista ? g.aristas.find((a) => a.id === sel.arista) : undefined;
  const nodoSel = sel.nodo ? g.nodos.find((n) => n.id === sel.nodo) : undefined;
  const aristasNodo = nodoSel ? visibles.filter((a) => a.origen === nodoSel.id || a.destino === nodoSel.id) : [];
  const nE = visibles.filter((a) => a.etiqueta.startsWith('E')).length;

  useCitas([
    { etiqueta: 'Aristas visibles', valor: `${visibles.length} de ${g.aristas.length}`, origen: `${g.meta.origen} · aristas[] con fecha ≤ ${corte} (investigacion/12 §C.3)` },
    { etiqueta: 'Con documento oficial (E)', valor: String(nE), origen: `${g.meta.origen} · aristas[].etiqueta empieza con "E"` },
    { etiqueta: 'Nodos donde "pegó" hoy (|var| ≥ 3 %)', valor: pegados.map((n) => n.id).join(', ') || 'ninguno', origen: 'mock/universo.json · variacionPct (SINTÉTICO)' },
    ...(aristaSel ? [{ etiqueta: `Arista fila ${aristaSel.fila}`, valor: `${aristaSel.origen} → ${aristaSel.destino}`, origen: `investigacion/12 §C.3 fila ${aristaSel.fila}, fuente ${aristaSel.fuente}` }] : []),
  ]);

  return (
    <>
      <h1>Grafo de la cadena <ChipSimulado meta={g.meta} /></h1>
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
        <label><input type="checkbox" checked={soloE} onChange={(e) => setSoloE(e.target.checked)} /> solo con documento oficial (E)</label>
        <span className="tenue">sentido de la flecha = quien vende → quien compra · punteada = NV (prensa o memoria) · borde ámbar = |var. día| ≥ 3 %</span>
      </div>
      <div className="rejilla">
        <Caja titulo={`Grafo · ${nodosVisibles.length} nodos · ${visibles.length} aristas`} clase="c8" sinRelleno>
          <div ref={contenedor} className="grafo" role="img" aria-label="Grafo de la cadena de la IA" />
          <div className="leyenda">
            {GRUPOS.map((gr) => <span key={gr.id}><i className="punto" style={{ background: gr.color }} />{gr.txt}</span>)}
          </div>
        </Caja>
        <div className="c4" style={{ display: 'grid', gap: 10, alignContent: 'start' }}>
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
                  <dt>nodo</dt><dd><b>{nodoSel.etiqueta}</b></dd>
                  <dt>capa</dt><dd>{capaTxt(nodoSel.capa)}</dd>
                  <dt>anillo</dt><dd>{nodoSel.anillo}</dd>
                  <dt>var. día</dt><dd className={claseSigno(porTicker.get(nodoSel.id)?.variacionPct)}>{varPct(porTicker.get(nodoSel.id)?.variacionPct ?? null)}</dd>
                </dl>
                <table className="t" style={{ marginTop: 8 }}>
                  <thead><tr><th>#</th><th>Arista</th><th>Tipo</th><th>Evid.</th></tr></thead>
                  <tbody>
                    {aristasNodo.map((a) => (
                      <tr key={a.id} onClick={() => setSel({ arista: a.id })} style={{ cursor: 'pointer' }}>
                        <td className="tenue">{a.fila}</td><td>{a.origen} → {a.destino}</td><td>{a.tipoTexto}</td><td>{a.etiqueta}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            ) : (
              <p className="tenue">Toca un nodo o una arista.</p>
            )}
          </Caja>
          <Caja titulo="Aristas visibles" sinRelleno>
            <div className="scroll" style={{ maxHeight: 330 }}>
              <table className="t">
                <thead><tr><th>#</th><th>Origen → destino</th><th>Fecha</th><th>Ev.</th></tr></thead>
                <tbody>
                  {[...visibles].sort((a, b) => b.fecha.localeCompare(a.fecha)).map((a) => (
                    <tr key={a.id} className={a.id === sel.arista ? 'sel' : ''} onClick={() => { setSel({ arista: a.id }); cyRef.current?.$(`#${a.id}`).select(); }} style={{ cursor: 'pointer' }} title={a.que}>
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
