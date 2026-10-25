import { useMemo } from 'react';
import { useCitas, useDatos, useNavegar, useTicker } from '../contexto';
import { Caja, Carga, ChipSimulado, Estatus, TituloVista } from '../componentes/comunes';
import { COLOR, GraficaRica } from '../componentes/graficas';
import type { ClienteEslabon } from '../datos';
import type { Instrumento, MarcaSenal, Senales, SerieVelas, Universo } from '../datos/tipos';
import { capaTxt, claseSigno, fechaHoraEt, nivel, unidadTxt, varPct, veces } from '../lib/formato';
import { fuerzaRelativa, rango52, variacionN, volumenRelativo } from '../lib/series';
import { datoVivo, EtiquetaVivo, useVivo, velaVivo } from '../vivo/contextoVivo';

/**
 * Las marcas de señales solo se pintan si son del mismo tipo que las velas (real con real, simulado con simulado):
 * nunca se mezclan señales simuladas sobre precios reales sin decirlo.
 */
export function marcasCompatibles(serie: SerieVelas, s: Senales | null): boolean {
  return !!s && s.meta.simulado === serie.meta.simulado;
}

/** Marcas del ticker: señales históricas + decisiones recientes (todas SIMULADAS mientras no haya paper). */
export function marcasDe(s: Senales | null, ticker: string): MarcaSenal[] {
  if (!s) return [];
  const desdeDecisiones: MarcaSenal[] = s.decisiones
    .filter((d) => d.ticker === ticker)
    .map((d) => ({ ticker, t: d.momento.slice(0, 10), hipotesis: d.hipotesis, accion: d.accion, resultado: d.resultado, texto: d.porque }));
  return [...(s.marcas ?? []).filter((m) => m.ticker === ticker), ...desdeDecisiones];
}

interface DatosGrafica {
  serie: SerieVelas;
  spy: SerieVelas | null;
  etf: SerieVelas | null;
  inst: Instrumento | undefined;
  senales: Senales | null;
  u: Universo;
}

async function cargarGrafica(c: ClienteEslabon, ticker: string): Promise<DatosGrafica> {
  const u = await c.universo();
  const inst = u.instrumentos.find((i) => i.ticker === ticker);
  const etfT = inst?.etfReferencia && inst.etfReferencia !== ticker ? inst.etfReferencia : null;
  const [serie, spy, etf, senales] = await Promise.all([
    c.velas(ticker),
    ticker === 'SPY' ? Promise.resolve(null) : c.velas('SPY').catch(() => null),
    etfT && etfT !== 'SPY' ? c.velas(etfT).catch(() => null) : Promise.resolve(null),
    c.senales().catch(() => null),
  ]);
  return { serie, spy, etf, inst, senales, u };
}

/** Gráfica rica del ticker activo, con leyenda que dice la unidad (índice simulado o USD). */
export function GraficaActiva({ ticker, clase = '' }: { ticker: string; clase?: string }) {
  const d = useDatos((c) => cargarGrafica(c, ticker), [ticker]);
  return <Carga estado={d}>{(x) => <CuerpoGrafica x={x} ticker={ticker} clase={clase} />}</Carga>;
}

function CuerpoGrafica({ x, ticker, clase }: { x: DatosGrafica; ticker: string; clase: string }) {
  // Memorizados: si cambian de identidad en cada render, la gráfica se reconstruye completa.
  const compatibles = marcasCompatibles(x.serie, x.senales);
  const marcas = useMemo(() => (compatibles ? marcasDe(x.senales, ticker) : []), [x.senales, ticker, compatibles]);
  const etf = useMemo(() => (x.etf ? { ticker: x.etf.ticker, velas: x.etf.velas } : null), [x.etf]);
  // Vela del día en vivo solo sobre velas reales (nunca sobre el índice simulado).
  const vivo = useVivo();
  const d = x.serie.meta.simulado || x.serie.unidad !== 'usd' ? null : datoVivo(vivo, x.u, x.inst);
  const vela = velaVivo(d, x.serie.velas[x.serie.velas.length - 1]?.t);
  return (
    <div className={`grafica-rica ${clase}`}>
      <div className="leyenda">
        <span><i style={{ background: COLOR.ma20 }} />MA20</span>
        <span><i style={{ background: COLOR.ma50 }} />MA50</span>
        <span><i style={{ background: COLOR.ma200 }} />MA200</span>
        {compatibles ? (
          <>
            <span><i className="punto" style={{ background: COLOR.marcaSube }} />señal subir</span>
            <span><i className="punto" style={{ background: COLOR.marcaBaja }} />bajar</span>
            <span><i className="punto" style={{ background: COLOR.marcaRech }} />rechazada por riesgo</span>
          </>
        ) : (
          <span className="tenue" title="Las señales todavía son simuladas: no se pintan sobre precios reales.">sin señales reales (las simuladas no se pintan aquí)</span>
        )}
        <span><i style={{ background: COLOR.rsSpy }} />FR vs SPY</span>
        {x.etf && <span><i style={{ background: COLOR.rsEtf }} />FR vs {x.etf.ticker}</span>}
        {vela && <EtiquetaVivo u={x.u} />}
        <span className="unidad">{unidadTxt(x.serie.unidad)}{x.serie.baseFecha ? ` · 100 = ${x.serie.baseFecha}` : ''}{!x.serie.meta.simulado && x.serie.velas.length ? ` · al cierre del ${x.serie.velas[x.serie.velas.length - 1].t} · ajustado por splits` : ''}</span>
      </div>
      <GraficaRica ticker={ticker} velas={x.serie.velas} unidad={x.serie.unidad} marcas={marcas} spy={x.spy?.velas ?? null} etf={etf} vivo={vela} />
    </div>
  );
}

async function cargarFicha(c: ClienteEslabon, ticker: string) {
  const base = await cargarGrafica(c, ticker);
  const [grafo, eventos, lab, conoc] = await Promise.all([
    c.grafo().catch(() => null),
    c.eventos().catch(() => null),
    c.laboratorio().catch(() => null),
    c.buscarConocimiento({ texto: ticker, fecha: base.u.sesion }).catch(() => null),
  ]);
  return { ...base, grafo, eventos, lab, conoc };
}

export type DatosFicha = Awaited<ReturnType<typeof cargarFicha>>;

export function useFicha(ticker: string) {
  return useDatos((c) => cargarFicha(c, ticker), [ticker]);
}

/** Lo que la ficha calcula (también lo usa el Aula para citar). */
export function resumenFicha(d: DatosFicha, ticker: string) {
  const velas = d.serie.velas;
  const r52 = rango52(velas);
  const vrel = volumenRelativo(velas);
  const v20 = variacionN(velas, 20);
  const frSpy = d.spy ? fuerzaRelativa(velas.slice(-61), d.spy.velas).at(-1)?.valor ?? null : null;
  const frEtf = d.etf ? fuerzaRelativa(velas.slice(-61), d.etf.velas).at(-1)?.valor ?? null : null;
  const aristas = (d.grafo?.aristas ?? []).filter((a) => (a.origen === ticker || a.destino === ticker) && a.fecha <= d.u.sesion);
  const clientes = aristas.filter((a) => a.origen === ticker);
  const proveedores = aristas.filter((a) => a.destino === ticker);
  const eventos = (d.eventos?.eventos ?? []).filter((e) => e.ticker === ticker || e.reacciones.some((r) => r.ticker === ticker) || e.rezagados.some((r) => r.ticker === ticker));
  const hip = (d.lab?.hipotesis ?? []).filter((h) => h.tickers.includes(ticker) || (d.inst && h.capas.includes(d.inst.capa)));
  const decisiones = (d.senales?.decisiones ?? []).filter((x) => x.ticker === ticker);
  return { r52, vrel, v20, frSpy, frEtf, clientes, proveedores, eventos, hip, decisiones };
}

/** Ficha de empresa: identidad, nivel, rango, volumen, relaciones, eventos e hipótesis. Sin controles de órdenes. */
export function FichaEmpresa({ ticker, d, compacta = false }: { ticker: string; d: DatosFicha; compacta?: boolean }) {
  const navegar = useNavegar();
  const i = d.inst;
  const r = resumenFicha(d, ticker);
  const unidad = d.serie.unidad;
  const ir = (t: string) => d.u.instrumentos.some((x) => x.ticker === t && x.precio != null) && navegar('ficha', t);
  return (
    <div className="ficha">
      <div className="ficha-cab">
        <span className="tk">{ticker}</span>
        <span className="nom">{i?.nombre}</span>
        <span className="niv">{nivel(i?.precio, unidad)}</span>
        <span className={`var ${claseSigno(i?.variacionPct)}`}>{varPct(i?.variacionPct)}</span>
        {i && <Estatus tono={i.anillo === 'nucleo' ? 'bien' : i.anillo === 'contexto' ? 'neutro' : 'aviso'}>{i.anillo}</Estatus>}
        <ChipSimulado meta={d.serie.meta} />
      </div>
      <dl className="datos">
        <dt>capa</dt><dd>{i ? capaTxt(i.capa) : '—'} · {i?.prioridad}</dd>
        <dt>SIC (México)</dt><dd>{i?.sicMx ?? '—'}</dd>
        <dt>liquidez</dt><dd>{i?.liquidez ?? '—'} USD/día aprox.</dd>
        <dt>20 sesiones</dt><dd className={claseSigno(r.v20)}>{varPct(r.v20)}</dd>
        <dt>volumen</dt><dd>{veces(r.vrel)} su promedio de 20 sesiones {r.vrel != null && r.vrel >= 1.8 && <Estatus tono="aviso">inusual</Estatus>}</dd>
        <dt>fuerza rel. 60d</dt>
        <dd>
          vs SPY <b className={claseSigno((r.frSpy ?? 100) - 100)}>{r.frSpy == null ? '—' : r.frSpy.toFixed(1)}</b>
          {d.etf && <> · vs {d.etf.ticker} <b className={claseSigno((r.frEtf ?? 100) - 100)}>{r.frEtf == null ? '—' : r.frEtf.toFixed(1)}</b></>}
          <span className="tenue"> (100 = igual)</span>
        </dd>
      </dl>
      {r.r52 && (
        <>
          <div className="seccion-t">Rango 52 semanas ({unidad === 'usd' ? 'USD' : 'índice'})</div>
          <div className="rango" title={`posición ${(r.r52.posicion * 100).toFixed(0)} % del rango`}>
            <i style={{ left: `calc(${(r.r52.posicion * 100).toFixed(1)}% - 0.09rem)` }} />
          </div>
          <div className="rango-txt"><span>{nivel(r.r52.min, unidad)}</span><span>{(r.r52.posicion * 100).toFixed(0)} % del rango</span><span>{nivel(r.r52.max, unidad)}</span></div>
        </>
      )}
      <div className="seccion-t">Relaciones en el grafo {d.grafo && <ChipSimulado meta={d.grafo.meta} />}</div>
      {r.clientes.length + r.proveedores.length === 0 ? (
        <p className="tenue" style={{ margin: 0 }}>Sin aristas curadas (el tope es ~40, solo las que piden H-IA1 y H-IA5).</p>
      ) : (
        <ul className="lista-mini">
          {r.clientes.slice(0, compacta ? 4 : 12).map((a) => (
            <li key={a.id}><span className="tenue">le vende a</span> <button className="vinculo" onClick={() => ir(a.destino)}>{a.destino}</button> <span className="seg">{a.tipoTexto} · {a.fecha} · {a.etiqueta.startsWith('E') ? 'E' : 'NV'}</span></li>
          ))}
          {r.proveedores.slice(0, compacta ? 4 : 12).map((a) => (
            <li key={a.id}><span className="tenue">le compra a</span> <button className="vinculo" onClick={() => ir(a.origen)}>{a.origen}</button> <span className="seg">{a.tipoTexto} · {a.fecha} · {a.etiqueta.startsWith('E') ? 'E' : 'NV'}</span></li>
          ))}
        </ul>
      )}
      <div className="seccion-t">Eventos recientes {d.eventos && <ChipSimulado meta={d.eventos.meta} />}</div>
      {r.eventos.length === 0 && (d.conoc?.documentos.length ?? 0) === 0 ? (
        <p className="tenue" style={{ margin: 0 }}>Sin eventos.</p>
      ) : (
        <ul className="lista-mini">
          {r.eventos.slice(0, compacta ? 3 : 6).map((e) => {
            const re = e.reacciones.find((x) => x.ticker === ticker);
            return (
              <li key={e.id}>
                <span className="tenue">{e.sesion}</span>
                <span>{e.titulo} {re && <b className={claseSigno(re.variacionPct)}>{varPct(re.variacionPct)}</b>} {e.ticker !== ticker && <span className="tenue">({re ? re.relacion : 'rezagado'})</span>}</span>
              </li>
            );
          })}
          {!compacta && d.conoc?.documentos.slice(0, 4).map((x) => (
            <li key={x.id}><span className="tenue">{x.ocurrio}</span><span>{x.titulo} <span className="tenue">[{x.etiqueta}]</span></span></li>
          ))}
        </ul>
      )}
      <div className="seccion-t">Hipótesis donde aparece {d.lab && <ChipSimulado meta={d.lab.meta} />}</div>
      {r.hip.length === 0 ? <p className="tenue" style={{ margin: 0 }}>Ninguna: es contexto u observado.</p> : (
        <ul className="lista-mini">
          {r.hip.map((h) => <li key={h.id}><b>{h.id}</b> <span className="seg">{h.familia} · {h.estado} · {h.veredicto}</span></li>)}
        </ul>
      )}
      {r.decisiones.length > 0 && (
        <>
          <div className="seccion-t">Decisiones del modelo (paper, simuladas) {d.senales && <ChipSimulado meta={d.senales.meta} />}</div>
          <ul className="lista-mini">
            {r.decisiones.map((x) => (
              <li key={x.id}><span className="tenue">{fechaHoraEt(x.momento).slice(0, 10)}</span><span>{x.hipotesis} {x.accion} → <Estatus tono={x.resultado === 'aprobada' ? 'bien' : x.resultado === 'recortada' ? 'aviso' : 'critico'}>{x.resultado}</Estatus> {x.motivosRiesgo[0] && <span className="tenue">{x.motivosRiesgo[0]}</span>}</span></li>
            ))}
          </ul>
        </>
      )}
      {!compacta && i?.nota && <p className="nota">Nota del universo: {i.nota}</p>}
    </div>
  );
}

export function citasFicha(d: DatosFicha, ticker: string) {
  const r = resumenFicha(d, ticker);
  const origen = d.serie.meta.origen;
  const marca = (m?: { simulado: boolean; origen: string }) => (m ? `${m.origen}${m.simulado ? ' (SIMULADO)' : ''}` : '—');
  return [
    { etiqueta: `Nivel ${ticker}`, valor: nivel(d.inst?.precio, d.serie.unidad), origen: `${origen} · último cierre (${unidadTxt(d.serie.unidad)})` },
    { etiqueta: 'Rango 52 semanas', valor: r.r52 ? `${(r.r52.posicion * 100).toFixed(0)} % del rango` : '—', origen: `${origen} · mín/máx de las últimas ${r.r52?.sesiones ?? 0} sesiones (src/lib/series.ts rango52)` },
    { etiqueta: 'Volumen vs promedio 20 d', valor: veces(r.vrel), origen: `${origen} · v(hoy) / media de v de las 20 sesiones previas` },
    { etiqueta: 'Fuerza relativa 60 d vs SPY', valor: r.frSpy == null ? '—' : r.frSpy.toFixed(1), origen: `(${ticker}/SPY) reescalado a 100 hace 60 sesiones, ${d.spy?.meta.origen ?? 'SPY'}` },
    { etiqueta: 'Aristas (clientes / proveedores)', valor: `${r.clientes.length} / ${r.proveedores.length}`, origen: `${marca(d.grafo?.meta)} · investigacion/12 §C.3` },
    { etiqueta: 'Hipótesis que lo usan', valor: r.hip.map((h) => h.id).join(', ') || 'ninguna', origen: `${marca(d.lab?.meta)} · hipotesis[].tickers / capas` },
  ];
}

export default function Ficha() {
  const [ticker, setTicker] = useTicker();
  const d = useFicha(ticker);
  const universo = useDatos((c) => c.universo());
  const opciones = useMemo(() => (universo.datos?.instrumentos ?? []).filter((i) => i.precio != null).map((i) => i.ticker).sort(), [universo.datos]);
  useCitas(d.datos ? citasFicha(d.datos, ticker) : null);
  return (
    <>
      <TituloVista titulo="Ficha y gráfica">
        <label className="filtros" style={{ margin: 0 }}>
          ticker{' '}
          <select value={ticker} onChange={(e) => setTicker(e.target.value)} aria-label="Ticker activo">
            {opciones.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </label>
        <span className="sub">velas diarias · medias 20/50/200 · marcas de señales · fuerza relativa</span>
      </TituloVista>
      <div className="rejilla">
        <Caja titulo={`${ticker} · gráfica rica`} clase="c8" sinRelleno>
          <div style={{ height: '40rem', display: 'flex', flexDirection: 'column' }}>
            <GraficaActiva ticker={ticker} />
          </div>
        </Caja>
        <Caja titulo="Ficha de empresa" clase="c4">
          <Carga estado={d}>{(x) => <FichaEmpresa ticker={ticker} d={x} />}</Carga>
        </Caja>
      </div>
    </>
  );
}
