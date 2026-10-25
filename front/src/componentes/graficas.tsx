import { useEffect, useRef } from 'react';
import {
  CandlestickSeries,
  ColorType,
  CrosshairMode,
  HistogramSeries,
  LineSeries,
  LineStyle,
  createChart,
  createSeriesMarkers,
  createTextWatermark,
  type ChartOptions,
  type DeepPartial,
  type IChartApi,
  type ISeriesApi,
  type SeriesMarker,
  type Time,
} from 'lightweight-charts';
import type { MarcaSenal, PuntoCurva, UnidadPrecio, Vela } from '../datos/tipos';
import { fuerzaRelativa, sma } from '../lib/series';

// Colores de lightweight-charts (no lee variables CSS). Velas y volumen en el estándar de trading (verde/rojo de
// TradingView); medias y líneas con los tonos del HUD.
export const COLOR = {
  fondo: 'rgba(0,0,0,0)', texto: '#8fa3c2', rejilla: 'rgba(22,35,60,0.55)', borde: '#16233c',
  sube: '#26a69a', baja: '#ef5350', volSube: 'rgba(38,166,154,0.38)', volBaja: 'rgba(239,83,80,0.38)',
  ma20: '#38bdf8', ma50: '#f5b544', ma200: '#c9d6ea', rsSpy: '#38e8d0', rsEtf: '#d55181', cartera: '#38e8d0', spy: '#8fa3c2',
  marcaSube: '#34d399', marcaBaja: '#f8716a', marcaRech: '#f5b544',
};

/** Tamaño de letra de la raíz (crece con el alto de la ventana: ley de escala del HUD). */
const tamRaiz = () => {
  if (typeof document === 'undefined') return 13;
  const px = parseFloat(getComputedStyle(document.documentElement).fontSize);
  return Number.isFinite(px) && px > 0 ? px : 13;
};

const opcionesBase = (): DeepPartial<ChartOptions> => ({
  autoSize: true,
  layout: {
    background: { type: ColorType.Solid, color: COLOR.fondo }, textColor: COLOR.texto,
    fontFamily: "'Cascadia Code', Consolas, monospace", fontSize: Math.round(tamRaiz() * 0.85), attributionLogo: true,
    panes: { separatorColor: COLOR.borde, separatorHoverColor: 'rgba(56,232,208,0.2)', enableResize: true },
  },
  grid: { vertLines: { color: COLOR.rejilla }, horzLines: { color: COLOR.rejilla } },
  rightPriceScale: { borderColor: COLOR.borde },
  timeScale: { borderColor: COLOR.borde, rightOffset: 4 },
  crosshair: { mode: CrosshairMode.Normal },
  localization: { locale: 'es-MX' },
});

function useGrafica(armar: (chart: IChartApi) => void, deps: unknown[]) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const chart = createChart(ref.current, opcionesBase());
    armar(chart);
    chart.timeScale().fitContent();
    return () => chart.remove();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return ref;
}

const marcaAgua = (chart: IChartApi, unidad: UnidadPrecio) => {
  if (unidad === 'usd') return;
  const pane = chart.panes()[0];
  if (!pane) return;
  createTextWatermark(pane, {
    horzAlign: 'center', vertAlign: 'center',
    lines: [{ text: 'ÍNDICE BASE 100 · SIMULADO', color: 'rgba(245,181,68,0.10)', fontSize: Math.round(tamRaiz() * 2.2), fontStyle: 'bold' }],
  });
};

/** Velas diarias + volumen (lightweight-charts, Apache 2.0, atribución de TradingView visible). */
export function GraficaVelas({ velas, titulo, unidad = 'indice_base100' }: { velas: Vela[]; titulo: string; unidad?: UnidadPrecio }) {
  const ref = useGrafica(
    (chart) => {
      const s = chart.addSeries(CandlestickSeries, { upColor: COLOR.sube, downColor: COLOR.baja, borderVisible: false, wickUpColor: COLOR.sube, wickDownColor: COLOR.baja });
      s.setData(velas.map((v) => ({ time: v.t, open: v.o, high: v.h, low: v.l, close: v.c })));
      const vol = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: 'vol', lastValueVisible: false, priceLineVisible: false });
      chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
      vol.setData(velas.map((v) => ({ time: v.t, value: v.v, color: v.c >= v.o ? COLOR.volSube : COLOR.volBaja })));
      marcaAgua(chart, unidad);
    },
    [velas, unidad],
  );
  return <div ref={ref} className="grafica" role="img" aria-label={`Velas diarias de ${titulo}`} />;
}

export interface PropsRica {
  ticker: string;
  velas: Vela[];
  unidad: UnidadPrecio;
  marcas?: MarcaSenal[];
  spy?: Vela[] | null;
  etf?: { ticker: string; velas: Vela[] } | null;
  /** Medias que se pintan (sesiones). */
  medias?: number[];
  clase?: string;
  /** Vela del día en vivo (IEX), posterior a la última vela de cierre; null = gráfica exactamente al cierre. */
  vivo?: Vela | null;
}

const COLOR_MEDIA: Record<number, string> = { 20: COLOR.ma20, 50: COLOR.ma50, 200: COLOR.ma200 };

/**
 * Gráfica rica estándar de trading: velas + volumen + medias móviles + marcadores de señales/decisiones del modelo,
 * y un segundo panel con la fuerza relativa contra SPY y contra el ETF de su capa (base 100). Un eje por panel.
 */
export function GraficaRica({ ticker, velas, unidad, marcas = [], spy, etf, medias = [20, 50, 200], clase = '', vivo = null }: PropsRica) {
  const serieVelas = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const conVivo = useRef(false);
  const ref = useGrafica(
    (chart) => {
      const s = chart.addSeries(CandlestickSeries, { upColor: COLOR.sube, downColor: COLOR.baja, borderVisible: false, wickUpColor: COLOR.sube, wickDownColor: COLOR.baja, title: ticker });
      s.setData(velas.map((v) => ({ time: v.t, open: v.o, high: v.h, low: v.l, close: v.c })));
      serieVelas.current = s;
      conVivo.current = false;
      const cierres = velas.map((v) => v.c);
      for (const n of medias) {
        const m = sma(cierres, n);
        const l = chart.addSeries(LineSeries, { color: COLOR_MEDIA[n] ?? COLOR.ma20, lineWidth: 1, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false, title: `MA${n}` });
        l.setData(velas.flatMap((v, i) => (m[i] == null ? [] : [{ time: v.t, value: Math.round(m[i]! * 100) / 100 }])));
      }
      const vol = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: 'vol', lastValueVisible: false, priceLineVisible: false });
      chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
      vol.setData(velas.map((v) => ({ time: v.t, value: v.v, color: v.c >= v.o ? COLOR.volSube : COLOR.volBaja })));

      const fechas = new Set(velas.map((v) => v.t));
      const lista: SeriesMarker<Time>[] = marcas
        .filter((m) => fechas.has(m.t))
        .sort((a, b) => a.t.localeCompare(b.t))
        .map((m) => {
          const arriba = m.accion === 'subir';
          const rech = m.resultado === 'rechazada';
          return {
            time: m.t,
            position: arriba ? 'belowBar' : 'aboveBar',
            shape: rech ? 'square' : m.accion === 'mantener' ? 'circle' : arriba ? 'arrowUp' : 'arrowDown',
            color: rech ? COLOR.marcaRech : arriba ? COLOR.marcaSube : m.accion === 'mantener' ? COLOR.texto : COLOR.marcaBaja,
            text: `${m.hipotesis} ${m.accion}${m.resultado !== 'aprobada' ? ` (${m.resultado})` : ''}`,
          } as SeriesMarker<Time>;
        });
      if (lista.length) createSeriesMarkers(s, lista);
      marcaAgua(chart, unidad);

      // Panel 2: fuerza relativa (base 100). Arriba de 100 = le gana a la referencia desde el inicio de la ventana.
      const rsSpy = spy && ticker !== 'SPY' ? fuerzaRelativa(velas, spy) : [];
      const rsEtf = etf && etf.ticker !== ticker ? fuerzaRelativa(velas, etf.velas) : [];
      if (rsSpy.length || rsEtf.length) {
        if (rsSpy.length) {
          const a = chart.addSeries(LineSeries, { color: COLOR.rsSpy, lineWidth: 2, priceLineVisible: false, title: 'FR vs SPY' }, 1);
          a.setData(rsSpy.map((p) => ({ time: p.t, value: p.valor })));
          a.createPriceLine({ price: 100, color: 'rgba(201,214,234,0.35)', lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: false, title: '' });
        }
        if (rsEtf.length) {
          const b = chart.addSeries(LineSeries, { color: COLOR.rsEtf, lineWidth: 2, lineStyle: LineStyle.Dotted, priceLineVisible: false, title: `FR vs ${etf!.ticker}` }, 1);
          b.setData(rsEtf.map((p) => ({ time: p.t, value: p.valor })));
        }
        const panes = chart.panes();
        panes[0]?.setStretchFactor(0.72);
        panes[1]?.setStretchFactor(0.28);
      }
    },
    [ticker, velas, unidad, marcas, spy, etf, medias.join(',')],
  );
  // La vela del día en vivo se actualiza sobre la serie existente (sin reconstruir la gráfica cada medio segundo).
  // Sin vivo (relay apagado o mercado cerrado) se restauran exactamente las velas de cierre.
  useEffect(() => {
    const s = serieVelas.current;
    if (!s) return;
    const ultima = velas[velas.length - 1]?.t;
    if (vivo && (!ultima || vivo.t > ultima)) {
      s.update({ time: vivo.t, open: vivo.o, high: vivo.h, low: vivo.l, close: vivo.c });
      conVivo.current = true;
    } else if (conVivo.current) {
      s.setData(velas.map((v) => ({ time: v.t, open: v.o, high: v.h, low: v.l, close: v.c })));
      conVivo.current = false;
    }
  }, [vivo?.t, vivo?.o, vivo?.h, vivo?.l, vivo?.c, velas, ticker, unidad, marcas, spy, etf]); // eslint-disable-line react-hooks/exhaustive-deps
  return <div ref={ref} className={`grafica ${clase}`} role="img" aria-label={`Gráfica de ${ticker}: velas, volumen, medias, señales y fuerza relativa`} />;
}

/** Cartera paper vs SPY, ambas indexadas a base 100 (un solo eje). */
export function GraficaCurva({ curva }: { curva: PuntoCurva[] }) {
  const ref = useGrafica(
    (chart) => {
      const a = chart.addSeries(LineSeries, { color: COLOR.cartera, lineWidth: 2, title: 'Cartera' });
      a.setData(curva.map((p) => ({ time: p.t, value: p.cartera })));
      const b = chart.addSeries(LineSeries, { color: COLOR.spy, lineWidth: 2, lineStyle: 2, title: 'SPY' });
      b.setData(curva.map((p) => ({ time: p.t, value: p.spy })));
    },
    [curva],
  );
  return <div ref={ref} className="grafica baja-altura" role="img" aria-label="Cartera paper contra SPY, base 100" />;
}

/** Mini gráfica (sparkline) en SVG puro: línea del cierre y punto final. */
export function MiniGrafica({ valores, alto = 30, ancho = 120 }: { valores: number[]; alto?: number; ancho?: number }) {
  if (valores.length < 2) return <svg className="spark" viewBox={`0 0 ${ancho} ${alto}`} aria-hidden="true" />;
  const min = Math.min(...valores);
  const max = Math.max(...valores);
  const x = (i: number) => (i / (valores.length - 1)) * ancho;
  const y = (v: number) => (max > min ? alto - 2 - ((v - min) / (max - min)) * (alto - 4) : alto / 2);
  const d = valores.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ');
  const sube = valores[valores.length - 1] >= valores[0];
  const color = sube ? '#34d399' : '#f8716a';
  return (
    <svg className="spark" viewBox={`0 0 ${ancho} ${alto}`} preserveAspectRatio="none" aria-hidden="true">
      <path d={`${d} L${ancho},${alto} L0,${alto} Z`} fill={sube ? 'rgba(52,211,153,0.08)' : 'rgba(248,113,106,0.08)'} stroke="none" />
      <path d={d} fill="none" stroke={color} strokeWidth={1.5} vectorEffect="non-scaling-stroke" />
      <circle cx={x(valores.length - 1)} cy={y(valores[valores.length - 1])} r={2.2} fill={color} />
    </svg>
  );
}
