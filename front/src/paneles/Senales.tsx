import { useMemo, useState } from 'react';
import { useCitas, useDatos } from '../contexto';
import { Caja, Carga, ChipSimulado, Estatus, Kpi, type Tono, TituloVista } from '../componentes/comunes';
import type { ResultadoRiesgo, Senales as TSenales } from '../datos/tipos';
import { capaTxt, fechaHoraEt, pct } from '../lib/formato';

const TONO: Record<ResultadoRiesgo, Tono> = { aprobada: 'bien', recortada: 'aviso', rechazada: 'critico' };

export default function Senales() {
  const s = useDatos((c) => c.senales());
  return <Carga estado={s}>{(d) => <Vista s={d} />}</Carga>;
}

function Vista({ s }: { s: TSenales }) {
  const [filtro, setFiltro] = useState<ResultadoRiesgo | 'todas'>('todas');
  const lista = useMemo(() => s.decisiones.filter((d) => filtro === 'todas' || d.resultado === filtro), [s, filtro]);
  const n = (r: ResultadoRiesgo) => s.decisiones.filter((d) => d.resultado === r).length;

  useCitas([
    { etiqueta: 'Decisiones', valor: String(s.decisiones.length), origen: `${s.meta.origen} · decisiones.length` },
    { etiqueta: 'Aprobadas / recortadas / rechazadas', valor: `${n('aprobada')} / ${n('recortada')} / ${n('rechazada')}`, origen: `${s.meta.origen} · decisiones[].resultado (lo decide el gestor de riesgo, F8)` },
  ]);

  return (
    <>
      <TituloVista titulo="Señales y decisiones"><ChipSimulado meta={s.meta} /></TituloVista>
      <div className="rejilla" style={{ marginBottom: '0.9rem' }}>
        <Kpi etiqueta="Decisiones" valor={s.decisiones.length} sub="últimas 2 sesiones" />
        <Kpi etiqueta="Aprobadas" valor={n('aprobada')} clase="sube" />
        <Kpi etiqueta="Recortadas por riesgo" valor={n('recortada')} />
        <Kpi etiqueta="Rechazadas por riesgo" valor={n('rechazada')} clase="baja" />
      </div>
      <div className="filtros">
        <div className="seg-btn" role="group" aria-label="Resultado">
          {(['todas', 'aprobada', 'recortada', 'rechazada'] as const).map((r) => (
            <button key={r} aria-pressed={filtro === r} onClick={() => setFiltro(r)}>{r}</button>
          ))}
        </div>
        <span className="tenue">La estrategia pide un peso; el gestor de riesgo aprueba, recorta o rechaza. Nada llega a ejecución sin pasar por él.</span>
      </div>
      <Caja titulo="Bitácora de decisiones (escenario A: decisión 22:45 ET → gestor 22:50 ET)" sinRelleno>
        <div className="scroll">
          <table className="t">
            <thead>
              <tr><th>Momento</th><th>Hipótesis</th><th>Ticker</th><th>Capa</th><th>Acción</th><th className="num">Pedido</th><th className="num">Final</th><th>Gestor de riesgo</th><th>Por qué (estrategia)</th><th>Motivo del gestor</th></tr>
            </thead>
            <tbody>
              {lista.map((d) => (
                <tr key={d.id}>
                  <td className="tenue">{fechaHoraEt(d.momento)}</td>
                  <td>{d.hipotesis}</td>
                  <td><b>{d.ticker}</b></td>
                  <td className="seg">{capaTxt(d.capa)}</td>
                  <td>{d.accion}</td>
                  <td className="num">{pct(d.pesoObjetivo, 2)}</td>
                  <td className="num">{pct(d.pesoFinal, 2)}</td>
                  <td><Estatus tono={TONO[d.resultado]}>{d.resultado}</Estatus></td>
                  <td className="seg" style={{ maxWidth: 260 }}>{d.porque}</td>
                  <td style={{ maxWidth: 320 }}>{d.motivosRiesgo.length ? d.motivosRiesgo.join(' · ') : <span className="tenue">—</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Caja>
      <p className="nota">{s.meta.nota}</p>
    </>
  );
}
