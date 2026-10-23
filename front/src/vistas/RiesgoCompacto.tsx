import { useCitas, useDatos } from '../contexto';
import { Carga, Estatus, Medidor } from '../componentes/comunes';
import type { EstadoRiesgo } from '../datos/tipos';
import { capaTxt, num, pct } from '../lib/formato';

/** Riesgo en una tarjeta: tema, capa más cargada, pérdida del día, drawdown, correlación y kill switch (solo lectura). */
export function RiesgoCompacto() {
  const r = useDatos((c) => c.riesgo());
  return (
    <Carga estado={r}>
      {(d) => <Cuerpo d={d} />}
    </Carga>
  );
}

function Cuerpo({ d }: { d: EstadoRiesgo }) {
  const topeTema = d.interruptorBurbuja.activo ? d.topes.temaIaConInterruptor : d.topes.temaIa;
  useCitas([
    { etiqueta: 'Exposición tema cadena IA', valor: `${pct(d.tema.peso)} de ${pct(topeTema, 0)}`, origen: `${d.meta.origen} · tema.peso` },
    { etiqueta: 'Drawdown', valor: pct(d.drawdownPct, 2), origen: `${d.meta.origen} · drawdownPct (pausa 10 %, fin 15 %)` },
    { etiqueta: 'Correlación 60 d vs SMH', valor: num(d.correlacionVsSmh), origen: `${d.meta.origen} · correlacionVsSmh (tope 0.85)` },
  ]);
  return (
    <div>
      <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.4rem' }}>
        {d.killSwitch.activo ? <Estatus tono="critico">kill switch ACTIVO</Estatus> : <Estatus tono="bien">kill switch apagado</Estatus>}
        <Estatus tono={d.interruptorBurbuja.activo ? 'critico' : 'neutro'}>H-IA5 {pct(d.interruptorBurbuja.retornoSmh2a, 0)} / {pct(d.interruptorBurbuja.umbral, 0)}</Estatus>
        <span className="chip neutro">día {pct(d.perdidaDiaPct, 2)}</span>
        <span className="chip neutro">DD {pct(d.drawdownPct, 1)}</span>
        <span className={`chip ${d.correlacionVsSmh > 0.85 ? 'critico' : 'neutro'}`}>ρ SMH {num(d.correlacionVsSmh)}</span>
      </div>
      <Medidor nombre="tema cadena IA" peso={d.tema.peso} tope={topeTema} />
      {d.capas.slice(0, 3).map((c) => <Medidor key={c.nombre} nombre={capaTxt(c.nombre)} peso={c.peso} tope={c.tope} escala={0.4} />)}
    </div>
  );
}
