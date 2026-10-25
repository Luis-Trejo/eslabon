import { useState } from 'react';
import { useCitas, useCliente, useDatos } from '../contexto';
import { Caja, Carga, ChipSimulado, Estatus, Kpi, Medidor, TituloVista } from '../componentes/comunes';
import type { EstadoKillSwitch, EstadoRiesgo, EventoRiesgo } from '../datos/tipos';
import { capaTxt, fechaHoraEt, num, pct } from '../lib/formato';

const TONO_EVENTO: Record<EventoRiesgo['tipo'], 'aviso' | 'critico' | 'serio' | 'neutro' | 'bien'> = {
  recorte: 'aviso', rechazo: 'critico', interruptor: 'serio', kill_switch: 'critico', datos: 'bien', info: 'neutro',
};

export default function Riesgo() {
  const r = useDatos((c) => c.riesgo());
  return <Carga estado={r}>{(d) => <Vista r={d} />}</Carga>;
}

function Vista({ r }: { r: EstadoRiesgo }) {
  const cliente = useCliente();
  const [kill, setKill] = useState<EstadoKillSwitch>(r.killSwitch);
  const [confirmando, setConfirmando] = useState(false);
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [bitacora, setBitacora] = useState<string[]>([]);

  const topeTema = r.interruptorBurbuja.activo ? r.topes.temaIaConInterruptor : r.topes.temaIa;
  const corrExcede = r.correlacionVsSmh > 0.85;

  async function confirmar() {
    setError(null);
    try {
      const nuevo = await cliente.cambiarKillSwitch(!kill.activo, motivo);
      setKill(nuevo);
      setBitacora((b) => [`${fechaHoraEt(nuevo.desde)} · kill switch ${nuevo.activo ? 'ACTIVADO' : 'desactivado'} · ${nuevo.motivo}`, ...b]);
      setConfirmando(false);
      setMotivo('');
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  useCitas([
    { etiqueta: 'Exposición tema cadena IA', valor: `${pct(r.tema.peso)} de ${pct(topeTema, 0)}`, origen: `${r.meta.origen} · tema.peso (Σ pesos de posiciones L01-L13 + SMH/SOXX/GRID en la cartera paper SIMULADA)` },
    { etiqueta: 'Capa más cargada', valor: r.capas[0] ? `${capaTxt(r.capas[0].nombre)} ${pct(r.capas[0].peso)}` : '—', origen: `${r.meta.origen} · capas[0] (tope 25 %, ARQUITECTURA-NUBE §7.1)` },
    { etiqueta: 'Correlación 60 d vs SMH', valor: num(r.correlacionVsSmh), origen: `${r.meta.origen} · correlacionVsSmh (retornos diarios de la curva paper vs SMH)` },
    { etiqueta: 'Interruptor H-IA5', valor: `${pct(r.interruptorBurbuja.retornoSmh2a, 0)} vs umbral ${pct(r.interruptorBurbuja.umbral, 0)}`, origen: `${r.meta.origen} · interruptorBurbuja (valor SIMULADO)` },
    { etiqueta: 'Kill switch', valor: kill.activo ? 'ACTIVO' : 'apagado', origen: 'estado simulado en el navegador (localStorage); en real: DynamoDB' },
  ]);

  return (
    <>
      <TituloVista titulo="Riesgo"><ChipSimulado meta={r.meta} /></TituloVista>
      <div className="rejilla" style={{ marginBottom: '0.9rem' }}>
        <Kpi etiqueta="Resultado del día" valor={pct(r.perdidaDiaPct, 2)} clase={r.perdidaDiaPct < 0 ? 'baja' : 'sube'} sub={`tope ${pct(-r.topes.perdidaDiaria, 0)} → kill switch`} />
        <Kpi etiqueta="Drawdown actual" valor={pct(r.drawdownPct, 2)} sub={`máx. ${pct(r.drawdownMaxPct, 2)} · pausa ${pct(-r.topes.drawdownPausa, 0)} · fin ${pct(-r.topes.drawdownFin, 0)}`} />
        <Kpi etiqueta="Correlación 60 d vs SMH" valor={num(r.correlacionVsSmh)} clase={corrExcede ? 'baja' : ''} sub={corrExcede ? '■ arriba del tope 0.85: se rechaza lo que la empeore' : 'tope 0.85'} />
        <div className="caja kpi c3">
          <div className="etq">Kill switch</div>
          <div className="val" style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
            {kill.activo ? <Estatus tono="critico">ACTIVO</Estatus> : <Estatus tono="bien">apagado</Estatus>}
            <button style={{ whiteSpace: 'nowrap' }} className={`btn ${kill.activo ? 'primario' : 'peligro'}`} onClick={() => setConfirmando(true)}>
              {kill.activo ? 'Desactivar kill switch…' : 'Activar kill switch…'}
            </button>
          </div>
          <div className="sub">{kill.desde ? `${fechaHoraEt(kill.desde)} · ${kill.motivo}` : 'sin cambios en esta sesión'} · SIMULADO</div>
        </div>
      </div>
      <div className="rejilla">
        <Caja titulo="Exposición por tema" clase="c6">
          <Medidor nombre="cadena IA" peso={r.tema.peso} tope={topeTema} />
          <p className="nota">
            Tope por tema {pct(r.topes.temaIa, 0)}; baja a {pct(r.topes.temaIaConInterruptor, 0)} si el interruptor de burbuja (H-IA5) se activa.
            Recorta proporcionalmente las órdenes que aumentan el tema.
          </p>
          <h3 style={{ fontSize: 12, margin: '12px 0 4px' }}>Interruptor de burbuja (H-IA5)</h3>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
            {r.interruptorBurbuja.activo ? <Estatus tono="critico">activo</Estatus> : <Estatus tono="bien">apagado</Estatus>}
            <span className="seg">SMH 2 años: {pct(r.interruptorBurbuja.retornoSmh2a, 0)} · umbral {pct(r.interruptorBurbuja.umbral, 0)}</span>
          </div>
          <Medidor nombre="SMH 2 años vs umbral" peso={r.interruptorBurbuja.retornoSmh2a} tope={r.interruptorBurbuja.umbral} escala={1.5} />
          <p className="nota">{r.interruptorBurbuja.nota}</p>
        </Caja>
        <Caja titulo="Exposición por capa (tope 25 % c/u)" clase="c6">
          {r.capas.map((c) => <Medidor key={c.nombre} nombre={capaTxt(c.nombre)} peso={c.peso} tope={c.tope} escala={0.4} />)}
          <p className="nota">Escala 0-40 % del capital; la línea blanca es el tope. ▲ = ≥ 90 % del tope, ■ = lo rebasa.</p>
        </Caja>
        <Caja titulo="Eventos de riesgo (risk_events)" clase="c12" sinRelleno>
          <table className="t">
            <thead><tr><th>Momento</th><th>Tipo</th><th>Detalle</th></tr></thead>
            <tbody>
              {bitacora.map((b, i) => (
                <tr key={`b${i}`}><td colSpan={3}><Estatus tono="critico">kill_switch</Estatus> {b} <span className="tenue">(esta sesión, SIMULADO)</span></td></tr>
              ))}
              {r.eventos.map((e, i) => (
                <tr key={i}>
                  <td className="tenue">{fechaHoraEt(e.momento)}</td>
                  <td><Estatus tono={TONO_EVENTO[e.tipo]}>{e.tipo}</Estatus></td>
                  <td>{e.detalle}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Caja>
      </div>
      <p className="nota">{r.meta.nota} El kill switch aquí solo cambia un estado simulado del navegador; no existe ningún control de órdenes en el centro de mando.</p>

      {confirmando && (
        <div className="modal-fondo" role="dialog" aria-modal="true" aria-labelledby="titulo-kill">
          <div className="modal">
            <h2 id="titulo-kill">{kill.activo ? 'Desactivar' : 'Activar'} el kill switch (SIMULADO)</h2>
            <p className="seg" style={{ marginTop: 0 }}>
              {kill.activo
                ? 'Al desactivarlo, el gestor de riesgo vuelve a aprobar decisiones según sus topes.'
                : 'Al activarlo, el gestor de riesgo no deja pasar nada nuevo hasta que lo quites.'}{' '}
              Hoy solo cambia un estado simulado en este navegador y queda en la bitácora.
            </p>
            <label className="seg" htmlFor="motivo-kill">Motivo (obligatorio, queda en bitácora)</label>
            <textarea id="motivo-kill" value={motivo} onChange={(e) => setMotivo(e.target.value)} autoFocus />
            {error && <div className="error">{error}</div>}
            <div className="acciones">
              <button className="btn" onClick={() => { setConfirmando(false); setError(null); }}>Cancelar</button>
              <button className={`btn ${kill.activo ? 'primario' : 'peligro'}`} disabled={!motivo.trim()} onClick={confirmar}>
                Confirmar {kill.activo ? 'desactivación' : 'activación'}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
