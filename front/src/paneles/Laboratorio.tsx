import { useCitas, useDatos } from '../contexto';
import { Caja, Carga, ChipSimulado, Estatus, Kpi, type Tono } from '../componentes/comunes';
import type { Hipotesis, Laboratorio as TLab } from '../datos/tipos';
import { sharpeMinimoPorSuerte } from '../lib/estadistica';
import { num, pct } from '../lib/formato';

const TONO_ESTADO: Record<Hipotesis['estado'], Tono> = {
  'pre-registro': 'neutro', backtest: 'aviso', validacion: 'aviso', paper: 'bien', archivada: 'neutro', pendiente: 'neutro',
};

export default function Laboratorio() {
  const l = useDatos((c) => c.laboratorio());
  return <Carga estado={l}>{(d) => <Vista l={d} />}</Carga>;
}

function Vista({ l }: { l: TLab }) {
  const totalIntentos = l.hipotesis.reduce((s, h) => s + h.intentos, 0);
  const filas = l.hipotesis.map((h) => {
    const sr0 = sharpeMinimoPorSuerte(h.intentos, h.observaciones);
    const supera = h.sharpeObservado != null && h.intentos > 0 ? h.sharpeObservado > sr0 : null;
    return { h, sr0, supera };
  });
  const conMuestra = filas.filter((f) => f.h.observaciones > 0);
  const tMediana = conMuestra.length ? conMuestra.map((f) => f.h.observaciones).sort((a, b) => a - b)[Math.floor(conMuestra.length / 2)] : 2520;
  const sr0Global = sharpeMinimoPorSuerte(totalIntentos, tMediana);

  useCitas([
    { etiqueta: 'N total de intentos', valor: String(totalIntentos), origen: `${l.meta.origen} · Σ hipotesis[].intentos (registro de intentos, src/eslabon/validacion/registro.py en real)` },
    { etiqueta: 'Sharpe mínimo por suerte (global)', valor: num(sr0Global), origen: `fórmula de Bailey-López de Prado con N=${totalIntentos}, T=${tMediana} sesiones (src/lib/estadistica.ts)` },
    { etiqueta: 'Familias abiertas este año', valor: `${l.familiasAbiertasAnio} de ${l.presupuestoFamiliasAnio}`, origen: `${l.meta.origen} · familiasAbiertasAnio (presupuesto D-019)` },
  ]);

  return (
    <>
      <h1>Laboratorio <ChipSimulado meta={l.meta} /></h1>
      <div className="rejilla" style={{ marginBottom: 10 }}>
        <Kpi etiqueta="Hipótesis registradas" valor={l.hipotesis.length} />
        <Kpi etiqueta="N total de intentos" valor={totalIntentos} sub="todas las variantes cuentan" />
        <Kpi etiqueta="Sharpe mínimo por suerte" valor={num(sr0Global)} sub={`con N=${totalIntentos} y T=${tMediana} sesiones`} />
        <Kpi etiqueta="Familias abiertas (año)" valor={`${l.familiasAbiertasAnio} / ${l.presupuestoFamiliasAnio}`} sub="presupuesto ≤ 12/año" />
      </div>
      <Caja titulo="Hipótesis, veredictos y conteo de intentos" sinRelleno>
        <div className="scroll">
          <table className="t">
            <thead>
              <tr>
                <th>ID</th><th>Familia</th><th>Esc.</th><th>Estado</th><th>Veredicto (propuesta)</th>
                <th className="num">N</th><th className="num">T</th><th className="num">Sharpe obs.</th>
                <th className="num" title="Máximo Sharpe esperado por pura suerte entre N intentos">Sharpe mín. suerte</th>
                <th className="num">DSR</th><th className="num">PBO</th><th>¿Pasa la suerte?</th>
              </tr>
            </thead>
            <tbody>
              {filas.map(({ h, sr0, supera }) => (
                <tr key={h.id} title={h.enunciado}>
                  <td><b>{h.id}</b>{h.conSesgoSeleccion && <span className="chip aviso" style={{ marginLeft: 4 }}>sesgo sel.</span>}</td>
                  <td style={{ minWidth: 200 }}>{h.familia}<div className="tenue" style={{ whiteSpace: 'normal', fontSize: 11 }}>{h.nota}</div></td>
                  <td className="tenue">{h.escenario}</td>
                  <td><Estatus tono={TONO_ESTADO[h.estado]}>{h.estado}</Estatus></td>
                  <td>{h.veredicto}</td>
                  <td className="num">{h.intentos}</td>
                  <td className="num">{h.observaciones || '—'}</td>
                  <td className="num">{num(h.sharpeObservado)}</td>
                  <td className="num">{h.intentos > 1 ? num(sr0) : '—'}</td>
                  <td className="num">{h.dsr == null ? '—' : pct(h.dsr, 0)}</td>
                  <td className="num">{h.pbo == null ? '—' : pct(h.pbo, 0)}</td>
                  <td>{supera == null ? <span className="tenue">sin datos</span> : supera ? <Estatus tono="bien">sí</Estatus> : <Estatus tono="critico">no</Estatus>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Caja>
      <p className="nota">
        «Sharpe mínimo por suerte» = SR₀ = √(252/T) · [(1−γ)·Φ⁻¹(1−1/N) + γ·Φ⁻¹(1−1/(N·e))], el máximo Sharpe anual que darían N
        intentos sin ventaja real (Bailey y López de Prado 2014). Un Sharpe observado por debajo es indistinguible de la suerte.
        DSR = Deflated Sharpe Ratio; PBO = probabilidad de sobreajuste (CSCV). {l.meta.nota}
      </p>
    </>
  );
}
