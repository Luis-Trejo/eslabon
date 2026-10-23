import { useMemo, useState } from 'react';
import { useCitas, useDatos } from '../contexto';
import { Caja, Carga, ChipSimulado, TituloVista } from '../componentes/comunes';
import type { MercadoCapas } from '../datos/tipos';
import { capaTxt, num } from '../lib/formato';
import { matrizCorrelacion } from '../lib/series';
import { colorCorrelacion } from '../lib/visual';

const VENTANAS = [20, 60, 120, 250] as const;

export default function Correlacion() {
  const d = useDatos((c) => c.capas());
  return <Carga estado={d}>{(m) => <Vista m={m} />}</Carga>;
}

function Vista({ m }: { m: MercadoCapas }) {
  const [ventana, setVentana] = useState<number>(60);
  const [sel, setSel] = useState<[number, number] | null>(null);
  const matriz = useMemo(() => matrizCorrelacion(m.capas.map((c) => c.serie), ventana), [m, ventana]);
  const pares = useMemo(() => {
    const out: { a: string; b: string; r: number }[] = [];
    m.capas.forEach((ca, i) => m.capas.forEach((cb, j) => { if (j > i && matriz[i][j] != null) out.push({ a: ca.id, b: cb.id, r: matriz[i][j]! }); }));
    return out.sort((x, y) => y.r - x.r);
  }, [m, matriz]);
  const media = pares.reduce((s, p) => s + p.r, 0) / Math.max(1, pares.length);
  const n = m.capas.length;

  useCitas([
    { etiqueta: 'Ventana', valor: `${ventana} sesiones`, origen: `${m.meta.origen} · retornos diarios de los índices por capa` },
    { etiqueta: 'Correlación media entre capas', valor: num(media), origen: `promedio de los ${pares.length} pares (Pearson, src/lib/series.ts)` },
    { etiqueta: 'Par más junto', valor: pares[0] ? `${capaTxt(pares[0].a)} ~ ${capaTxt(pares[0].b)} ${num(pares[0].r)}` : '—', origen: 'matriz de correlación' },
    { etiqueta: 'Par más independiente', valor: pares.at(-1) ? `${capaTxt(pares.at(-1)!.a)} ~ ${capaTxt(pares.at(-1)!.b)} ${num(pares.at(-1)!.r)}` : '—', origen: 'matriz de correlación' },
  ]);

  return (
    <>
      <TituloVista titulo="Correlación entre capas">
        <ChipSimulado meta={m.meta} />
        <span className="sub">índices equiponderados por capa · retornos diarios · Pearson</span>
      </TituloVista>
      <div className="filtros">
        <div className="seg-btn" role="group" aria-label="Ventana">
          {VENTANAS.map((v) => <button key={v} aria-pressed={ventana === v} onClick={() => setVentana(v)}>{v} sesiones</button>)}
        </div>
        <span className="escala-color">
          {[-1, -0.5, 0, 0.5, 1].map((r) => <span key={r} style={{ display: 'inline-flex', flexDirection: 'column', alignItems: 'center' }}><i style={{ background: colorCorrelacion(r) }} />{r}</span>)}
        </span>
      </div>
      <div className="rejilla">
        <Caja titulo={`Matriz ${n}×${n} · ${ventana} sesiones`} clase="c8">
          <div className="matriz" style={{ gridTemplateColumns: `9rem repeat(${n}, minmax(0, 1fr))` }} role="table" aria-label="Matriz de correlación entre capas">
            <span />
            {m.capas.map((c) => <span key={c.id} className="eje col">{capaTxt(c.id)}</span>)}
            {m.capas.map((ca, i) => (
              <div key={ca.id} style={{ display: 'contents' }} role="row">
                <span className="eje">{capaTxt(ca.id)}</span>
                {m.capas.map((cb, j) => {
                  const r = matriz[i][j];
                  return (
                    <span
                      key={cb.id}
                      role="cell"
                      className={`celda-c ${sel && ((sel[0] === i && sel[1] === j) || (sel[0] === j && sel[1] === i)) ? 'sel' : ''}`}
                      style={{ background: colorCorrelacion(r) }}
                      title={`${capaTxt(ca.id)} ~ ${capaTxt(cb.id)}: ${num(r)}`}
                      onPointerEnter={() => setSel([i, j])}
                    >
                      {i === j ? '' : num(r, 2).replace('0.', '.')}
                    </span>
                  );
                })}
              </div>
            ))}
          </div>
        </Caja>
        <div className="c4 pila">
          <Caja titulo="Pares más juntos">
            <table className="t"><tbody>{pares.slice(0, 8).map((p) => <tr key={p.a + p.b}><td>{capaTxt(p.a)} ~ {capaTxt(p.b)}</td><td className="num">{num(p.r)}</td></tr>)}</tbody></table>
          </Caja>
          <Caja titulo="Pares más independientes">
            <table className="t"><tbody>{pares.slice(-8).reverse().map((p) => <tr key={p.a + p.b}><td>{capaTxt(p.a)} ~ {capaTxt(p.b)}</td><td className="num">{num(p.r)}</td></tr>)}</tbody></table>
          </Caja>
        </div>
      </div>
      <p className="nota">{m.meta.nota} Una correlación alta entre capas quiere decir que diversificar entre ellas casi no reduce el riesgo: por eso existe el tope por tema (60 %).</p>
    </>
  );
}
