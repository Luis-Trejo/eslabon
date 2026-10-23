import { useEffect, useMemo, useRef } from 'react';
import cytoscape, { type Core, type ElementDefinition } from 'cytoscape';
import type { AristaGrafo, EventoMercado, Grafo, Instrumento, NodoGrafo } from '../datos/tipos';
import { varPct } from '../lib/formato';
import { GRUPOS, grupoDe } from '../lib/visual';

export interface Seleccion {
  nodo?: string;
  arista?: string;
}

/**
 * Posiciones por columnas: cada grupo de capas es una columna, ordenadas de proveedor a comprador (energía → chips →
 * redes → nube → laboratorios). Como la flecha va de quien vende a quien compra, el flujo se lee de izquierda a derecha.
 */
function posiciones(nodos: NodoGrafo[], aristas: AristaGrafo[], proporcion = 1.6) {
  const grado = new Map<string, number>();
  for (const a of aristas) {
    grado.set(a.origen, (grado.get(a.origen) ?? 0) + 1);
    grado.set(a.destino, (grado.get(a.destino) ?? 0) + 1);
  }
  const porGrupo = new Map<string, NodoGrafo[]>();
  for (const n of nodos) {
    const g = grupoDe(n.capa, n.id).id;
    porGrupo.set(g, [...(porGrupo.get(g) ?? []), n]);
  }
  const ANCHO_SUB = 145;
  const ALTO = 40;
  const SEP = 70;
  // Filas por columna: se elige el número que deja el dibujo con la proporción (ancho/alto) del contenedor, para que
  // al ajustar a la vista las etiquetas queden lo más grandes posible.
  const tamanos = GRUPOS.map((g) => porGrupo.get(g.id)?.length ?? 0).filter((n) => n > 0);
  const medir = (filas: number) => {
    const ancho = tamanos.reduce((s, n) => s + Math.ceil(n / filas) * ANCHO_SUB + SEP + 60, 0); // + relleno de la columna y etiqueta
    const alto = Math.max(...tamanos.map((n) => Math.ceil(n / Math.ceil(n / filas)))) * ALTO + 70;
    return ancho / alto;
  };
  let FILAS = 9;
  let mejor = Infinity;
  for (let f = 4; f <= 30; f++) {
    const d = Math.abs(Math.log(medir(f) / proporcion));
    if (d < mejor) { mejor = d; FILAS = f; }
  }
  const pos = new Map<string, { x: number; y: number; grupo: string }>();
  let x0 = 0;
  for (const g of GRUPOS) {
    const lista = (porGrupo.get(g.id) ?? []).sort((a, b) => (grado.get(b.id) ?? 0) - (grado.get(a.id) ?? 0) || a.id.localeCompare(b.id));
    if (lista.length === 0) continue;
    const subcols = Math.ceil(lista.length / FILAS);
    const filas = Math.ceil(lista.length / subcols);
    lista.forEach((n, k) => {
      const sc = Math.floor(k / filas);
      const fila = k % filas;
      // escalonado leve entre subcolumnas para que las aristas no se encimen en línea recta
      pos.set(n.id, { x: x0 + sc * ANCHO_SUB, y: fila * ALTO + (sc % 2) * (ALTO / 2) - (filas * ALTO) / 2, grupo: g.id });
    });
    x0 += subcols * ANCHO_SUB + SEP;
  }
  return pos;
}

export function GrafoCadena({ g, porTicker, aristas, seleccion, alSeleccionar, evento, clase = '' }: {
  g: Grafo;
  porTicker: Map<string, Instrumento>;
  aristas: AristaGrafo[];
  seleccion: Seleccion;
  alSeleccionar: (s: Seleccion) => void;
  evento?: EventoMercado | null;
  clase?: string;
}) {
  const contenedor = useRef<HTMLDivElement>(null);
  const cyRef = useRef<Core | null>(null);
  const alSel = useRef(alSeleccionar);
  alSel.current = alSeleccionar;

  const nodos = useMemo(() => {
    const ids = new Set(aristas.flatMap((a) => [a.origen, a.destino]));
    return g.nodos.filter((n) => ids.has(n.id));
  }, [g, aristas]);

  // Construcción (solo cuando cambian nodos o aristas visibles).
  useEffect(() => {
    if (!contenedor.current) return;
    const caja = contenedor.current;
    const pos = posiciones(nodos, aristas, caja.clientWidth > 0 && caja.clientHeight > 0 ? caja.clientWidth / caja.clientHeight : 1.6);
    const gruposUsados = new Set([...pos.values()].map((p) => p.grupo));
    const elementos: ElementDefinition[] = [
      ...GRUPOS.filter((x) => gruposUsados.has(x.id)).map((x) => ({ data: { id: `col-${x.id}`, label: x.txt.toUpperCase(), color: x.color }, classes: 'columna' })),
      ...nodos.map((n) => {
        const v = porTicker.get(n.id)?.variacionPct ?? null;
        const p = pos.get(n.id)!;
        return {
          data: { id: n.id, parent: `col-${p.grupo}`, label: v == null ? n.etiqueta : `${n.etiqueta}  ${varPct(v, 1)}`, color: grupoDe(n.capa, n.id).color, pego: v != null && Math.abs(v) >= 3 ? 1 : 0, cotiza: n.cotiza ? 1 : 0 },
          position: { x: p.x, y: p.y },
        };
      }),
      ...aristas.map((a) => ({ data: { id: a.id, source: a.origen, target: a.destino, nv: a.etiqueta.startsWith('E') ? 0 : 1, label: a.tipoTexto } })),
    ];
    const cy = cytoscape({
      container: contenedor.current,
      elements: elementos,
      style: [
        { selector: 'node', style: {
          'background-color': 'data(color)', label: 'data(label)', color: '#dceaff', 'font-size': 14, 'font-family': 'Cascadia Code, Consolas, monospace',
          'text-valign': 'center', 'text-halign': 'right', 'text-margin-x': 7, width: 16, height: 16, 'border-width': 2, 'border-color': '#04060b',
          'text-outline-color': '#04060b', 'text-outline-width': 3, 'min-zoomed-font-size': 6,
        } },
        { selector: 'node[cotiza = 0]', style: { shape: 'round-rectangle', 'background-opacity': 0.55, color: '#93a6c4' } },
        { selector: 'node[pego = 1]', style: { 'border-color': '#f5b544', 'border-width': 3, width: 22, height: 22 } },
        { selector: 'node.columna', style: {
          'background-color': 'data(color)', 'background-opacity': 0.05, 'border-color': 'data(color)', 'border-opacity': 0.35, 'border-width': 1, 'border-style': 'dashed',
          shape: 'round-rectangle', label: 'data(label)', 'text-valign': 'top', 'text-halign': 'center', 'text-margin-y': -8, color: 'data(color)', 'font-size': 12,
          'font-weight': 'bold', padding: '26px', 'text-outline-width': 0, 'text-wrap': 'wrap', 'text-max-width': '260px',
        } },
        { selector: 'edge', style: { width: 1.6, 'line-color': '#2a3b5a', 'target-arrow-color': '#2a3b5a', 'target-arrow-shape': 'triangle', 'arrow-scale': 0.9, 'curve-style': 'bezier', opacity: 0.9 } },
        { selector: 'edge[nv = 1]', style: { 'line-style': 'dashed' } },
        { selector: '.apagado', style: { opacity: 0.38 } },
        { selector: 'node.sel', style: { 'border-color': '#e8f1ff', 'border-width': 3, width: 24, height: 24, 'font-size': 15, 'font-weight': 'bold', 'z-index': 10 } },
        { selector: 'node.arriba', style: { 'border-color': '#38bdf8', 'border-width': 3 } },
        { selector: 'node.abajo', style: { 'border-color': '#38e8d0', 'border-width': 3 } },
        { selector: 'edge.arriba', style: { 'line-color': '#38bdf8', 'target-arrow-color': '#38bdf8', width: 2.6, opacity: 1 } },
        { selector: 'edge.abajo', style: { 'line-color': '#38e8d0', 'target-arrow-color': '#38e8d0', width: 2.6, opacity: 1 } },
        { selector: 'node.reacciona-sube', style: { 'border-color': '#34d399', 'border-width': 4, width: 24, height: 24 } },
        { selector: 'node.reacciona-baja', style: { 'border-color': '#f8716a', 'border-width': 4, width: 24, height: 24 } },
        { selector: 'node.origen', style: { 'border-color': '#f5b544', 'border-width': 5, width: 28, height: 28, 'font-weight': 'bold' } },
        { selector: 'edge.propaga', style: { 'line-color': '#f5b544', 'target-arrow-color': '#f5b544', width: 3, opacity: 1 } },
        { selector: 'edge:selected', style: { 'line-color': '#e8f1ff', 'target-arrow-color': '#e8f1ff', label: 'data(label)', 'font-size': 11, color: '#e8f1ff', 'text-outline-color': '#04060b', 'text-outline-width': 3 } },
      ],
      layout: { name: 'preset', padding: 30 },
      wheelSensitivity: 0.25,
      minZoom: 0.2,
      maxZoom: 4,
      boxSelectionEnabled: false,
      autoungrabify: true,
    });
    cy.on('tap', 'node', (e) => !e.target.hasClass('columna') && alSel.current({ nodo: e.target.id() }));
    cy.on('tap', 'edge', (e) => alSel.current({ arista: e.target.id() }));
    cy.on('tap', (e) => e.target === cy && alSel.current({}));
    cy.fit(undefined, 30);
    cyRef.current = cy;
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(() => { cy.resize(); cy.fit(undefined, 30); }) : null;
    ro?.observe(contenedor.current);
    return () => {
      ro?.disconnect();
      cy.destroy();
      cyRef.current = null;
    };
  }, [nodos, aristas, porTicker]);

  // Resaltado (sin reconstruir): cadena aguas arriba/abajo del nodo seleccionado o propagación del evento.
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy || typeof cy.batch !== 'function') return;
    cy.batch(() => {
      cy.elements().removeClass('apagado sel arriba abajo reacciona-sube reacciona-baja origen propaga');
      if (seleccion.nodo && cy.getElementById(seleccion.nodo).nonempty()) {
        const n = cy.getElementById(seleccion.nodo);
        const arriba = n.predecessors();
        const abajo = n.successors();
        cy.elements().not('.columna').addClass('apagado');
        n.removeClass('apagado').addClass('sel');
        arriba.removeClass('apagado').addClass('arriba');
        abajo.removeClass('apagado').addClass('abajo');
      } else if (evento) {
        const ids = new Set(evento.reacciones.map((r) => r.ticker));
        cy.elements().not('.columna').addClass('apagado');
        for (const r of evento.reacciones) {
          const el = cy.getElementById(r.ticker);
          if (el.empty()) continue;
          el.removeClass('apagado').addClass(r.ticker === evento.ticker ? 'origen' : (r.variacionPct ?? 0) >= 0 ? 'reacciona-sube' : 'reacciona-baja');
          if (r.aristaId) cy.getElementById(r.aristaId).removeClass('apagado').addClass('propaga');
        }
        if (ids.size && cy.getElementById(evento.ticker).empty()) cy.elements().not('.columna').removeClass('apagado');
      }
      if (seleccion.arista) cy.getElementById(seleccion.arista).select();
    });
  }, [seleccion.nodo, seleccion.arista, evento, nodos, aristas]);

  const zoom = (f: number) => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.zoom({ level: cy.zoom() * f, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } });
  };

  return (
    <div className="grafo-marco">
      <div className="zoom">
        <button className="btn" onClick={() => zoom(1.25)} aria-label="Acercar">+</button>
        <button className="btn" onClick={() => zoom(0.8)} aria-label="Alejar">−</button>
        <button className="btn" onClick={() => cyRef.current?.fit(undefined, 30)} aria-label="Ajustar a la vista" title="Ajustar">⤢</button>
      </div>
      <div ref={contenedor} className={`grafo ${clase}`} role="img" aria-label="Grafo de la cadena de la IA por capas" />
    </div>
  );
}
