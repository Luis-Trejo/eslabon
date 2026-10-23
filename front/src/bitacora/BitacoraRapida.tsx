import { useEffect, useState, type FormEvent } from 'react';
import { useBitacoraRapida } from '../contexto';
import { agregarNota } from './almacen';
import { hoyCdmx } from '../lib/formato';

/**
 * Bitácora rápida (F14): modal que abre el Aula con la observación precargada. Guarda en el mismo almacén que el
 * panel Bitácora (localStorage), así que la nota aparece allí como candidata a hipótesis.
 */
export function BitacoraRapida({ alGuardar }: { alGuardar?: () => void }) {
  const [borrador, anotar] = useBitacoraRapida();
  const [texto, setTexto] = useState('');
  const [tickers, setTickers] = useState('');
  const [fecha, setFecha] = useState(hoyCdmx());
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!borrador) return;
    setTexto(borrador.observacion);
    setTickers(borrador.tickers);
    setFecha(borrador.fechaObservacion ?? hoyCdmx());
    setError(null);
  }, [borrador]);

  if (!borrador) return null;
  const cerrar = () => anotar(null);
  const guardar = (e: FormEvent) => {
    e.preventDefault();
    try {
      agregarNota({ fechaObservacion: fecha, observacion: texto, tickers });
      alGuardar?.();
      cerrar();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };
  return (
    <div className="modal-fondo" role="dialog" aria-modal="true" aria-labelledby="titulo-bit-rapida" onKeyDown={(e) => e.key === 'Escape' && cerrar()}>
      <form className="modal cian" onSubmit={guardar}>
        <h2 id="titulo-bit-rapida">Anotar en la bitácora</h2>
        <div className="fila">
          <label className="seg" htmlFor="br-fecha">Día observado</label>
          <input id="br-fecha" type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
          <label className="seg" htmlFor="br-tickers">Tickers</label>
          <input id="br-tickers" type="text" value={tickers} onChange={(e) => setTickers(e.target.value)} />
        </div>
        <label className="seg" htmlFor="br-obs">¿Qué viste? (queda como candidata a hipótesis)</label>
        <textarea id="br-obs" value={texto} onChange={(e) => setTexto(e.target.value)} autoFocus />
        {error && <div className="error" role="alert">{error}</div>}
        <p className="nota">Se guarda solo en este navegador. Después pasa por pre-registro antes de tocar datos (F14).</p>
        <div className="acciones">
          <button type="button" className="btn" onClick={cerrar}>Cancelar</button>
          <button type="submit" className="btn primario" disabled={!texto.trim()}>Guardar nota</button>
        </div>
      </form>
    </div>
  );
}
