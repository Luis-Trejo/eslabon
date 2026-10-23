import { useState, type FormEvent } from 'react';
import { useCitas } from '../contexto';
import { Caja, Estatus, TituloVista } from '../componentes/comunes';
import { agregarNota, cambiarEstado, exportar, leerNotas, type NotaBitacora } from '../bitacora/almacen';
import { fechaHoraEt, hoyCdmx } from '../lib/formato';

export default function Bitacora() {
  const [notas, setNotas] = useState<NotaBitacora[]>(() => leerNotas());
  const [fecha, setFecha] = useState(hoyCdmx());
  const [texto, setTexto] = useState('');
  const [tickers, setTickers] = useState('');
  const [error, setError] = useState<string | null>(null);

  const candidatas = notas.filter((n) => n.estado === 'candidata').length;
  useCitas([
    { etiqueta: 'Notas en la bitácora', valor: String(notas.length), origen: 'localStorage del navegador · clave eslabon.bitacora.v1' },
    { etiqueta: 'Candidatas a hipótesis', valor: String(candidatas), origen: 'notas[].estado = "candidata"' },
  ]);

  const guardar = (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      agregarNota({ fechaObservacion: fecha, observacion: texto, tickers });
      setNotas(leerNotas());
      setTexto('');
      setTickers('');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const descargar = () => {
    const blob = new Blob([JSON.stringify(exportar(notas), null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `bitacora-kike-${hoyCdmx()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bitacora">
      <TituloVista titulo="Bitácora de Kike"><span className="chip neutro">local · este navegador</span><span className="sub">tus observaciones → candidatas a hipótesis (F14)</span></TituloVista>
      <div className="rejilla">
        <Caja titulo="Nueva observación" clase="c5">
          <form className="formulario" onSubmit={guardar}>
            <div className="fila">
              <label htmlFor="bit-fecha" className="seg">Día observado</label>
              <input id="bit-fecha" type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
              <label htmlFor="bit-tickers" className="seg">Tickers</label>
              <input id="bit-tickers" type="text" value={tickers} onChange={(e) => setTickers(e.target.value)} placeholder="NVDA, VRT, MOD" />
            </div>
            <label htmlFor="bit-obs" className="seg">¿Qué viste?</label>
            <textarea id="bit-obs" value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="p. ej.: los de enfriamiento reaccionan un día después que NVDA" />
            {error && <div className="error" role="alert">{error}</div>}
            <div className="fila">
              <button type="submit" className="btn primario" disabled={!texto.trim()}>Guardar nota</button>
              <button type="button" className="btn" onClick={descargar} disabled={notas.length === 0}>Exportar JSON ({notas.length})</button>
            </div>
          </form>
          <p className="nota">
            Cada nota queda con fecha y se vuelve <b>candidata a hipótesis</b> (F14). Entra por la misma puerta que todo: pre-registro y
            validación. Se guarda solo en este navegador (localStorage); exporta el JSON para pasarlo a la rueda. Nada se borra: una nota se
            puede marcar como descartada.
          </p>
        </Caja>
        <Caja titulo={`Notas · ${notas.length} (${candidatas} candidatas)`} clase="c7" sinRelleno>
          <div className="scroll" style={{ maxHeight: 600 }}>
            <table className="t">
              <thead><tr><th>Día</th><th>Observación</th><th>Tickers</th><th>Estado</th><th>Anotada</th><th /></tr></thead>
              <tbody>
                {notas.length === 0 && <tr><td colSpan={6} className="tenue">Sin notas todavía.</td></tr>}
                {notas.map((n) => (
                  <tr key={n.id} style={{ opacity: n.estado === 'descartada' ? 0.55 : 1 }}>
                    <td className="tenue">{n.fechaObservacion}</td>
                    <td style={{ maxWidth: 380, whiteSpace: 'pre-wrap' }}>{n.observacion}</td>
                    <td>{n.tickers.join(', ') || '—'}</td>
                    <td>{n.estado === 'candidata' ? <Estatus tono="bien">candidata</Estatus> : <Estatus tono="neutro">descartada</Estatus>}</td>
                    <td className="tenue">{fechaHoraEt(n.creada)}</td>
                    <td>
                      <button className="btn" onClick={() => setNotas(cambiarEstado(n.id, n.estado === 'candidata' ? 'descartada' : 'candidata'))}>
                        {n.estado === 'candidata' ? 'Descartar' : 'Reactivar'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Caja>
      </div>
    </div>
  );
}
