import { useState, type FormEvent } from 'react';
import { useCitas, useDatos } from '../contexto';
import { Caja, Carga, ChipSimulado, Estatus, TituloVista } from '../componentes/comunes';
import type { ConsultaConocimiento, ResultadoConocimiento } from '../datos/tipos';
import { fechaHoraEt } from '../lib/formato';

const EJEMPLOS: ConsultaConocimiento[] = [
  { texto: 'META', fecha: '2025-12-31' },
  { texto: 'OpenAI', fecha: '2025-10-10' },
  { texto: 'TSM', fecha: '2026-05-01' },
  { texto: 'energía AMZN', fecha: '2024-12-31' },
];

export default function Conocimiento() {
  const [consulta, setConsulta] = useState<ConsultaConocimiento>({ texto: 'MSFT', fecha: '2025-10-01' });
  const [borrador, setBorrador] = useState(consulta);
  const r = useDatos((c) => c.buscarConocimiento(consulta), [consulta.texto, consulta.fecha]);

  const enviar = (e: FormEvent) => {
    e.preventDefault();
    if (/^\d{4}-\d{2}-\d{2}$/.test(borrador.fecha)) setConsulta({ ...borrador });
  };

  return (
    <>
      <TituloVista titulo="Conocimiento"><ChipSimulado meta={r.datos?.meta} /><span className="sub">¿qué se sabía de X el día T?</span></TituloVista>
      <form className="filtros" onSubmit={enviar} role="search">
        <label>¿qué se sabía de</label>
        <input type="search" value={borrador.texto} onChange={(e) => setBorrador({ ...borrador, texto: e.target.value })} placeholder="ticker, empresa o tema" aria-label="Qué (X)" />
        <label>el día</label>
        <input type="date" value={borrador.fecha} onChange={(e) => setBorrador({ ...borrador, fecha: e.target.value })} aria-label="Fecha de corte (T)" />
        <button type="submit" className="btn primario">Consultar</button>
        <span className="tenue">ejemplos:</span>
        {EJEMPLOS.map((x) => (
          <button key={x.texto + x.fecha} type="button" className="btn" onClick={() => { setBorrador(x); setConsulta(x); }}>
            {x.texto} @ {x.fecha}
          </button>
        ))}
      </form>
      <Carga estado={r}>{(d) => <Resultados r={d} />}</Carga>
    </>
  );
}

function Resultados({ r }: { r: ResultadoConocimiento }) {
  useCitas([
    { etiqueta: 'Documentos visibles al día T', valor: String(r.documentos.length), origen: `${r.meta.origen} · filtro publicado ≤ ${r.consulta.fecha} 23:59 hora de Nueva York (FUNCIONAL §6.2 regla 1)` },
    { etiqueta: 'Coinciden pero se publicaron después', valor: String(r.excluidosPorFecha), origen: 'excluidos por point-in-time: usarlos sería look-ahead' },
  ]);
  return (
    <>
      <p className="seg" style={{ margin: '0 0 8px' }}>
        <b>{r.documentos.length}</b> documento(s) sobre «{r.consulta.texto || 'todo'}» publicados a más tardar el <b>{r.consulta.fecha}</b>.{' '}
        {r.excluidosPorFecha > 0 && <span className="chip aviso">▲ {r.excluidosPorFecha} coinciden pero se supieron después (excluidos: sería look-ahead)</span>}
      </p>
      <Caja titulo="Resultados (más reciente primero)" sinRelleno>
        <div className="scroll">
          <table className="t">
            <thead><tr><th>Publicado (se supo)</th><th>Ocurrió</th><th>Tipo</th><th>Tickers</th><th>Título y resumen</th><th>Evidencia</th><th>Fuente</th></tr></thead>
            <tbody>
              {r.documentos.length === 0 && <tr><td colSpan={7} className="tenue">No hay nada publicado con esos términos a esa fecha. El tutor diría: «no hay dato».</td></tr>}
              {r.documentos.map((d) => (
                <tr key={d.id}>
                  <td className="tenue">{fechaHoraEt(d.publicado)}</td>
                  <td className="tenue">{d.ocurrio}</td>
                  <td>{d.tipo}</td>
                  <td>{d.tickers.join(', ') || '—'}</td>
                  <td style={{ maxWidth: 420 }}><b>{d.titulo}</b><div className="seg">{d.resumen}</div></td>
                  <td><Estatus tono={d.etiqueta === 'EVIDENCIA' ? 'bien' : d.etiqueta === 'SIMULADO' ? 'aviso' : 'serio'}>{d.etiqueta}</Estatus></td>
                  <td className="seg" style={{ maxWidth: 220 }}>{d.fuente}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Caja>
      <p className="nota">{r.meta.nota} Todo texto externo se muestra como dato (texto plano), nunca como instrucción ni HTML.</p>
    </>
  );
}
