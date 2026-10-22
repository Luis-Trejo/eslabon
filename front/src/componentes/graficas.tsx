import { useEffect, useRef } from 'react';
import {
  CandlestickSeries,
  ColorType,
  CrosshairMode,
  HistogramSeries,
  LineSeries,
  createChart,
  type DeepPartial,
  type ChartOptions,
  type IChartApi,
} from 'lightweight-charts';
import type { PuntoCurva, Vela } from '../datos/tipos';

// Colores de lightweight-charts (no lee variables CSS).
const C = { fondo: '#12151a', texto: '#9aa4af', rejilla: '#1a1f26', borde: '#232a33', sube: '#26a69a', baja: '#ef5350', serie1: '#3987e5', serie2: '#9aa4af' };

const opcionesBase: DeepPartial<ChartOptions> = {
  autoSize: true,
  layout: { background: { type: ColorType.Solid, color: C.fondo }, textColor: C.texto, fontFamily: 'Consolas, monospace', fontSize: 11, attributionLogo: true },
  grid: { vertLines: { color: C.rejilla }, horzLines: { color: C.rejilla } },
  rightPriceScale: { borderColor: C.borde },
  timeScale: { borderColor: C.borde },
  crosshair: { mode: CrosshairMode.Normal },
  localization: { locale: 'es-MX' },
};

function useGrafica(armar: (chart: IChartApi) => void, deps: unknown[]) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const chart = createChart(ref.current, opcionesBase);
    armar(chart);
    chart.timeScale().fitContent();
    return () => chart.remove();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return ref;
}

/** Velas diarias + volumen (lightweight-charts, Apache 2.0, atribución de TradingView visible). */
export function GraficaVelas({ velas, titulo }: { velas: Vela[]; titulo: string }) {
  const ref = useGrafica(
    (chart) => {
      const s = chart.addSeries(CandlestickSeries, {
        upColor: C.sube, downColor: C.baja, borderVisible: false, wickUpColor: C.sube, wickDownColor: C.baja,
      });
      s.setData(velas.map((v) => ({ time: v.t, open: v.o, high: v.h, low: v.l, close: v.c })));
      const vol = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: 'vol', lastValueVisible: false, priceLineVisible: false });
      chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
      vol.setData(velas.map((v) => ({ time: v.t, value: v.v, color: v.c >= v.o ? 'rgba(38,166,154,0.35)' : 'rgba(239,83,80,0.35)' })));
    },
    [velas],
  );
  return <div ref={ref} className="grafica" role="img" aria-label={`Velas diarias de ${titulo}`} />;
}

/** Cartera paper vs SPY, ambas indexadas a base 100 (un solo eje). */
export function GraficaCurva({ curva }: { curva: PuntoCurva[] }) {
  const ref = useGrafica(
    (chart) => {
      const a = chart.addSeries(LineSeries, { color: C.serie1, lineWidth: 2, title: 'Cartera' });
      a.setData(curva.map((p) => ({ time: p.t, value: p.cartera })));
      const b = chart.addSeries(LineSeries, { color: C.serie2, lineWidth: 2, lineStyle: 2, title: 'SPY' });
      b.setData(curva.map((p) => ({ time: p.t, value: p.spy })));
    },
    [curva],
  );
  return <div ref={ref} className="grafica baja-altura" role="img" aria-label="Cartera paper contra SPY, base 100" />;
}
