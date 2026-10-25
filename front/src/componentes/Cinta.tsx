import { useMemo } from 'react';
import { useDatos, useNavegar, useTicker } from '../contexto';
import { claseSigno, varPct } from '../lib/formato';

/** Cinta de precios (ticker tape): núcleo P0 + contexto. Se pausa con el mouse encima; clic → ficha. */
export function Cinta() {
  const u = useDatos((c) => c.universo());
  const [activo] = useTicker();
  const navegar = useNavegar();
  const lista = useMemo(
    () => (u.datos?.instrumentos ?? []).filter((i) => i.precio != null && (i.anillo === 'contexto' || (i.anillo === 'nucleo' && i.prioridad === 'P0'))),
    [u.datos],
  );
  if (!u.datos || lista.length === 0) return <div className="cinta" aria-hidden="true"><div className="pista"><span style={{ padding: '0.5rem 1rem' }}>&nbsp;</span></div></div>;
  const unidad = u.datos.unidadPrecio === 'usd' ? 'USD' : 'idx';
  // Se duplica la lista para que el desplazamiento (−50 %) cierre el ciclo sin salto.
  return (
    <div className="cinta" aria-label="Cinta de precios">
      <span className="etq-cinta">{unidad === 'idx' ? 'ÍNDICE 100 · SIM' : `USD · CIERRE ${u.datos.sesion}`}</span>
      <div className="pista">
        {[0, 1].map((copia) =>
          lista.map((i) => (
            <button
              key={`${copia}-${i.ticker}`}
              className={i.ticker === activo ? 'activo' : ''}
              onClick={() => navegar('ficha', i.ticker)}
              tabIndex={copia ? -1 : 0}
              aria-hidden={copia ? true : undefined}
            >
              <b>{i.ticker}</b>
              <span>{i.precio?.toFixed(2)}</span>
              <span className={claseSigno(i.variacionPct)}>{varPct(i.variacionPct)}</span>
            </button>
          )),
        )}
      </div>
    </div>
  );
}
