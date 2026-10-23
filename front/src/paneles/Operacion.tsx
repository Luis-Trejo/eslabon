import { useCitas, useDatos } from '../contexto';
import { Caja, Carga, ChipSimulado, Estatus, Kpi, type Tono, TituloVista } from '../componentes/comunes';
import type { EstadoOperacion, Pipeline } from '../datos/tipos';
import { fechaHoraEt, num, pct, usd } from '../lib/formato';

const TONO: Record<Pipeline['estado'], Tono> = { ok: 'bien', retrasado: 'aviso', falla: 'critico', pendiente: 'neutro' };

export default function Operacion() {
  const o = useDatos((c) => c.operacion());
  return <Carga estado={o}>{(d) => <Vista o={d} />}</Carga>;
}

function Vista({ o }: { o: EstadoOperacion }) {
  const g = o.gasto;
  const uso = g.acumuladoUsd / g.topeUsd;
  const usoPron = g.pronosticoUsd / g.topeUsd;
  const ultima = o.pipelines.filter((p) => p.ultimaIngesta).sort((a, b) => Date.parse(b.ultimaIngesta!) - Date.parse(a.ultimaIngesta!))[0];
  const n = (e: Pipeline['estado']) => o.pipelines.filter((p) => p.estado === e).length;

  useCitas([
    { etiqueta: `Gasto ${g.mes}`, valor: `${usd(g.acumuladoUsd)} de ${usd(g.topeUsd, 0)}`, origen: `${o.meta.origen} · gasto.acumuladoUsd (en real: Cost Explorer, etiqueta proyecto=eslabon)` },
    { etiqueta: 'Pronóstico de cierre de mes', valor: usd(g.pronosticoUsd), origen: `${o.meta.origen} · gasto.pronosticoUsd` },
    { etiqueta: 'Pipelines ok / retrasados / pendientes', valor: `${n('ok')} / ${n('retrasado')} / ${n('pendiente')}`, origen: `${o.meta.origen} · pipelines[].estado (en real: Step Functions + tabla ops)` },
  ]);

  const escala = g.topeUsd * g.frenoAl;
  return (
    <>
      <TituloVista titulo="Datos y operación"><ChipSimulado meta={o.meta} /></TituloVista>
      <div className="rejilla" style={{ marginBottom: '0.9rem' }}>
        <Kpi etiqueta={`Gasto ${g.mes}`} valor={usd(g.acumuladoUsd)} sub={`${pct(uso, 1)} del tope de ${usd(g.topeUsd, 0)}`} />
        <Kpi etiqueta="Pronóstico del mes" valor={usd(g.pronosticoUsd)} sub={`${pct(usoPron, 0)} del tope`} />
        <Kpi etiqueta="Pipelines" valor={`${n('ok')} ok`} sub={`${n('retrasado')} retrasado · ${n('falla')} falla · ${n('pendiente')} pendiente`} />
        <Kpi etiqueta="Última ingesta" valor={ultima ? fechaHoraEt(ultima.ultimaIngesta).slice(5) : '—'} sub={ultima?.nombre} />
      </div>
      <div className="rejilla">
        <Caja titulo="Gasto del mes vs tope (AWS Budgets)" clase="c5">
          <div className="medidor" style={{ gridTemplateColumns: '90px 1fr 120px' }}>
            <span>acumulado</span>
            <div className="pista" role="meter" aria-label="Gasto acumulado" aria-valuenow={g.acumuladoUsd} aria-valuemin={0} aria-valuemax={escala}>
              <div className={`relleno ${uso >= 1 ? 'excede' : uso >= 0.8 ? 'cerca' : ''}`} style={{ width: `${Math.min(100, (g.acumuladoUsd / escala) * 100)}%` }} />
              <div className="relleno" style={{ width: `${Math.min(100, (g.pronosticoUsd / escala) * 100)}%`, opacity: 0.25 }} />
              {g.alertas.map((a) => <div key={a} className="tope" style={{ left: `${(a * g.topeUsd / escala) * 100}%`, opacity: a === 1 ? 1 : 0.4 }} title={`alerta ${pct(a, 0)}`} />)}
            </div>
            <span className="v">{usd(g.acumuladoUsd)}</span>
          </div>
          <p className="nota">Marcas: alertas al {g.alertas.map((a) => pct(a, 0)).join(' / ')}; freno automático al {pct(g.frenoAl, 0)} (niega RunInstances, RunTask, Bedrock y SageMaker a roles de Eslabón). Sombra = pronóstico.</p>
          <table className="t" style={{ marginTop: '0.6rem' }}>
            <thead><tr><th>Servicio</th><th className="num">USD</th><th className="num">% del mes</th></tr></thead>
            <tbody>
              {g.porServicio.map((s) => (
                <tr key={s.servicio}><td>{s.servicio}</td><td className="num">{num(s.usd)}</td><td className="num">{pct(s.usd / g.acumuladoUsd, 0)}</td></tr>
              ))}
            </tbody>
          </table>
        </Caja>
        <Caja titulo="Salud de pipelines" clase="c7" sinRelleno>
          <div className="scroll">
            <table className="t">
              <thead><tr><th>Pipeline</th><th>Horario</th><th>Estado</th><th>Última ingesta</th><th className="num">Filas</th><th>Calidad</th></tr></thead>
              <tbody>
                {o.pipelines.map((p) => (
                  <tr key={p.id} title={p.destino}>
                    <td>{p.nombre}</td>
                    <td className="tenue">{p.horario}</td>
                    <td><Estatus tono={TONO[p.estado]}>{p.estado}</Estatus></td>
                    <td className="seg">{fechaHoraEt(p.ultimaIngesta)}</td>
                    <td className="num">{p.filas ?? '—'}</td>
                    <td className="seg">{p.calidad}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Caja>
      </div>
      <p className="nota">{o.meta.nota}</p>
    </>
  );
}
