import { useCitas, useDatos } from '../contexto';
import { Caja, Carga, ChipSimulado, Kpi, TituloVista } from '../componentes/comunes';
import { GraficaCurva } from '../componentes/graficas';
import type { Portafolio } from '../datos/tipos';
import { capaTxt, claseSigno, num, pct, usd, varPct } from '../lib/formato';

export default function Posiciones() {
  const p = useDatos((c) => c.posiciones());
  return <Carga estado={p}>{(d) => <Vista p={d} />}</Carga>;
}

function Vista({ p }: { p: Portafolio }) {
  const ini = p.curva[0];
  const fin = p.curva[p.curva.length - 1];
  const retCartera = fin.cartera / ini.cartera - 1;
  const retSpy = fin.spy / ini.spy - 1;
  const exceso = retCartera - retSpy;

  useCitas([
    { etiqueta: 'Capital paper', valor: usd(p.capitalUsd), origen: `${p.meta.origen} · capitalUsd = Σ valor + efectivo` },
    { etiqueta: 'PnL del día', valor: usd(p.pnlDiaUsd), origen: `${p.meta.origen} · Σ cantidad × (cierre hoy − cierre ayer)` },
    { etiqueta: 'Cartera vs SPY', valor: `${varPct(retCartera * 100)} vs ${varPct(retSpy * 100)}`, origen: `${p.meta.origen} · curva[] (base 100 el ${ini.t})` },
  ]);

  return (
    <>
      <TituloVista titulo="Posiciones y resultado"><ChipSimulado meta={p.meta} /><span className="chip neutro">modo {p.modo} · {p.broker}</span></TituloVista>
      <div className="rejilla" style={{ marginBottom: '0.9rem' }}>
        <Kpi etiqueta="Capital (paper)" valor={usd(p.capitalUsd, 0)} sub={`efectivo ${usd(p.efectivoUsd, 0)}`} />
        <Kpi etiqueta="PnL del día" valor={usd(p.pnlDiaUsd)} clase={claseSigno(p.pnlDiaUsd)} />
        <Kpi etiqueta="PnL acumulado" valor={usd(p.pnlTotalUsd)} clase={claseSigno(p.pnlTotalUsd)} sub={`desde ${ini.t}`} />
        <Kpi etiqueta="Exceso vs SPY" valor={varPct(exceso * 100)} clase={claseSigno(exceso)} sub={`cartera ${varPct(retCartera * 100)} · SPY ${varPct(retSpy * 100)}`} />
      </div>
      <div className="rejilla">
        <Caja titulo="Cartera paper vs SPY (base 100)" clase="c6" sinRelleno>
          <div className="leyenda">
            <span><i style={{ background: '#38e8d0' }} />Cartera paper {num(fin.cartera)}</span>
            <span><i style={{ background: '#8fa3c2' }} />SPY {num(fin.spy)} (punteada)</span>
          </div>
          <GraficaCurva curva={p.curva} />
        </Caja>
        <Caja titulo={`Posiciones · ${p.posiciones.length}`} clase="c6" sinRelleno>
          <div className="scroll" style={{ maxHeight: '24rem' }}>
            <table className="t">
              <thead><tr><th>Ticker</th><th>Capa</th><th className="num">Cant.</th><th className="num" title="Índice base 100 mientras los datos sean simulados">Nivel</th><th className="num">Peso</th><th className="num">PnL día</th><th className="num">PnL total</th></tr></thead>
              <tbody>
                {[...p.posiciones].sort((a, b) => b.peso - a.peso).map((x) => (
                  <tr key={x.ticker} title={`costo promedio ${num(x.costoPromedio)}`}>
                    <td><b>{x.ticker}</b></td>
                    <td className="seg">{capaTxt(x.capa)}</td>
                    <td className="num">{num(x.cantidad, 4)}</td>
                    <td className="num">{num(x.precio)}</td>
                    <td className="num">{pct(x.peso)}</td>
                    <td className={`num ${claseSigno(x.pnlDia)}`}>{num(x.pnlDia)}</td>
                    <td className={`num ${claseSigno(x.pnlTotal)}`}>{num(x.pnlTotal)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Caja>
      </div>
      <p className="nota">{p.meta.nota} Solo lectura: el centro de mando no envía órdenes; la ejecución vive detrás del gestor de riesgo y el candado de dinero real vive fuera del front.</p>
    </>
  );
}
