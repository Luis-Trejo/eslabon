import { useMemo } from 'react';
import { useDatos, useNavegar, useTicker } from '../contexto';
import { claseSigno, varPct } from '../lib/formato';
import { datoVivo, horaEt, textoVivo, tituloVivo, useVivo, vivoActivo } from '../vivo/contextoVivo';

/**
 * Cinta de precios (ticker tape): núcleo P0 + contexto. Se pausa con el mouse encima; clic → ficha.
 * Con el relay en vivo y el mercado abierto, superpone precio y % del día de IEX (marca discreta); si no, es la del cierre.
 */
export function Cinta() {
  const u = useDatos((c) => c.universo());
  const [activo] = useTicker();
  const navegar = useNavegar();
  const vivo = useVivo();
  const lista = useMemo(
    () => (u.datos?.instrumentos ?? []).filter((i) => i.precio != null && (i.anillo === 'contexto' || (i.anillo === 'nucleo' && i.prioridad === 'P0'))),
    [u.datos],
  );
  if (!u.datos || lista.length === 0) return <div className="cinta" aria-hidden="true"><div className="pista"><span style={{ padding: '0.5rem 1rem' }}>&nbsp;</span></div></div>;
  const unidad = u.datos.unidadPrecio === 'usd' ? 'USD' : 'idx';
  const enVivo = vivoActivo(vivo, u.datos);
  const prueba = enVivo && vivo.modo === 'prueba' ? vivo.precios.FAKEPACA : undefined;
  // Se duplica la lista para que el desplazamiento (−50 %) cierre el ciclo sin salto.
  return (
    <div className={`cinta${enVivo ? ' en-vivo' : ''}`} aria-label="Cinta de precios">
      {enVivo ? (
        <span className="etq-cinta vivo" title={tituloVivo(vivo)}>{textoVivo(vivo)}</span>
      ) : (
        <span className="etq-cinta">{unidad === 'idx' ? 'ÍNDICE 100 · SIM' : `USD · CIERRE ${u.datos.sesion}`}</span>
      )}
      <div className="pista">
        {[0, 1].map((copia) => [
          prueba && (
            <span key={`${copia}-FAKEPACA`} className="prueba-vivo" aria-hidden={copia ? true : undefined} title="Stream de prueba v2/test: no es un precio de mercado">
              <b>FAKEPACA</b>
              <span>{prueba.p.toFixed(2)}</span>
              <span className="tenue">PRUEBA · {horaEt(prueba.t)}</span>
            </span>
          ),
          ...lista.map((i) => {
            const d = datoVivo(vivo, u.datos, i);
            const precio = d ? d.precio : i.precio;
            const variacion = d ? d.variacionPct : i.variacionPct;
            return (
              <button
                key={`${copia}-${i.ticker}`}
                className={`${i.ticker === activo ? 'activo' : ''}${d ? ' vivo' : ''}`.trim()}
                onClick={() => navegar('ficha', i.ticker)}
                tabIndex={copia ? -1 : 0}
                aria-hidden={copia ? true : undefined}
                title={d ? `${i.ticker} en vivo (IEX) · ${horaEt(d.t)} · ${d.origen === 'ws' ? 'stream' : 'snapshot 60 s'} · % contra el cierre oficial del ${i.ultimaSesion ?? u.datos!.sesion}` : undefined}
              >
                <b>{i.ticker}</b>
                <span>{precio?.toFixed(2)}</span>
                <span className={claseSigno(variacion)}>{varPct(variacion)}</span>
              </button>
            );
          }),
        ])}
      </div>
    </div>
  );
}
