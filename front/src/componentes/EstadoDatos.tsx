import { useEffect, useRef, useState } from 'react';
import { useCliente, useDatos } from '../contexto';
import type { ClienteEslabon } from '../datos';
import type { ConMeta, MetaExportacion } from '../datos/tipos';
import { ChipSimulado } from './comunes';

/** Cada cuánto se relee `datos/meta.json` para detectar una exportación nueva. */
export const MS_REVISION = 5 * 60 * 1000;

/** true si hay que recargar la página: cambió la fecha de corte de la exportación. */
export function debeRecargar(anterior: string | null, nueva: string | null): boolean {
  return anterior != null && nueva != null && anterior !== nueva;
}

/**
 * Meta de la exportación (solo con datos reales). Relee meta.json cada 5 minutos y recarga la página cuando cambia la
 * fecha de corte (la tarea programada exportó un cierre nuevo).
 */
export function useExportacion(recargar: () => void = () => location.reload()): MetaExportacion | null {
  const cliente = useCliente();
  const [meta, setMeta] = useState<MetaExportacion | null>(null);
  const corte = useRef<string | null>(null);
  useEffect(() => {
    if (!cliente.exportacion) return;
    let vivo = true;
    const revisar = () =>
      cliente
        .exportacion?.()
        .then((m) => {
          if (!vivo) return;
          if (debeRecargar(corte.current, m.fechaCorte)) return recargar();
          corte.current = m.fechaCorte;
          setMeta(m);
        })
        .catch(() => undefined); // si falla una revisión, se queda lo que hay
    revisar();
    const t = setInterval(revisar, MS_REVISION);
    return () => {
      vivo = false;
      clearInterval(t);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cliente]);
  return meta;
}

const TEXTO_FUENTE: Record<ClienteEslabon['fuente'], string> = {
  simulado: 'ClienteSimulado (mock/)',
  archivos: 'datos reales al cierre (datos/)',
  api: 'ClienteApi',
};

/** Banner superior: qué es real, qué es simulado y que nada es dinero real. Único `role="status"` de la página. */
export function Banner({ meta }: { meta: MetaExportacion | null }) {
  const cliente = useCliente();
  if (cliente.fuente === 'archivos') {
    return (
      <div className="banner-simulado banner-real" role="status">
        ◆ PRECIOS REALES AL CIERRE {meta ? `DEL ${meta.fechaCorte}` : ''} (no es tiempo real) · señales, posiciones, riesgo,
        eventos y grafo SIMULADOS · paper · sin dinero real ◆
      </div>
    );
  }
  return (
    <div className="banner-simulado" role="status">
      ◆ DATOS SIMULADOS · paper · sin dinero real ◆{cliente.aviso && <span className="aviso-fuente"> · {cliente.aviso}</span>}
    </div>
  );
}

export function ChipFuente() {
  const cliente = useCliente();
  const clase = cliente.fuente === 'simulado' ? 'simulado' : cliente.fuente === 'archivos' ? 'bien' : 'neutro';
  return <span className={`chip ${clase}`}>fuente: {TEXTO_FUENTE[cliente.fuente]}</span>;
}

/** "datos al AAAA-MM-DD (cierre)" con el estado de los cuadres del exportador en el title. */
export function Frescura({ meta }: { meta: MetaExportacion | null }) {
  if (!meta) return null;
  const c = meta.cuadres;
  const x = c.cruceFuentes;
  const tono = c.estado === 'ok' ? 'bien' : c.estado === 'aviso' ? 'aviso' : 'critico';
  const detalle = [
    `Exportado ${meta.exportado}; ventana ${meta.ventana.desde}..${meta.ventana.hasta} (${meta.ventana.sesiones} sesiones).`,
    `Cuadre de cierres entre las dos fuentes (${x.sesion}): ${x.filas} filas, ${x.coincidenPct ?? '—'} % < ${x.tolerancia}, dif. máx. ${x.difMaxPct ?? '—'} % (${x.difMaxTicker ?? '—'}).`,
    `Tickers con dato en la última sesión: ${c.tickersUltimaSesion.conDato} de ${c.tickersUltimaSesion.esperados}.`,
    `Barras dudosas exportadas: ${c.barrasDudosas.exportadas.length}.`,
    ...c.avisos.map((a) => `Aviso: ${a}`),
    'Se revisa cada 5 min; recarga sola cuando hay un cierre nuevo.',
  ].join('\n');
  return (
    <span className="frescura">
      <span className="chip neutro" title={detalle}>datos al {meta.fechaCorte} (cierre)</span>
      <span className={`chip ${tono}`} title={detalle}>cuadre {c.estado}</span>
    </span>
  );
}

/** Chip real/simulado de cualquier dato del cliente (lee su `meta`; los clientes cachean, no duplica lecturas). */
export function ChipDe({ cargar }: { cargar: (c: ClienteEslabon) => Promise<ConMeta> }) {
  const d = useDatos(cargar);
  if (!d.datos) return null;
  return <ChipSimulado meta={d.datos.meta} />;
}

const fmt = (v: number | null, unidad: string) => (v == null ? '—' : unidad === 'índice' ? v.toFixed(1) : v.toFixed(2));

/** Macro vigente (FRED): 10a, 2a, pendiente, VIX, dólar. Solo si el cliente tiene datos reales. */
export function MacroMini() {
  const cliente = useCliente();
  const d = useDatos((c) => (c.macro ? c.macro() : Promise.resolve(null)));
  if (!cliente.macro || !d.datos) return null;
  return (
    <span className="macro-mini" title={`${d.datos.meta.origen}\n${d.datos.meta.nota ?? ''}`}>
      {d.datos.series.map((s) => (
        <span key={s.id} title={`${s.nombre} (${s.id}) al ${s.fecha ?? '—'}; previo ${fmt(s.previo, s.unidad)} al ${s.fechaPrevio ?? '—'}`}>
          <small>{s.id}</small> {fmt(s.valor, s.unidad)}
        </span>
      ))}
    </span>
  );
}
