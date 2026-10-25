import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { PanelActivo, useBitacoraRapida, useCitas, useCitasAula, useDatos, useTicker } from '../contexto';
import { Caja, Carga, ChipSimulado } from '../componentes/comunes';
import { Cinta } from '../componentes/Cinta';
import { Banner, ChipDe, ChipFuente, Frescura, MacroMini } from '../componentes/EstadoDatos';
import { BotonAnotar } from '../aula/Aula';
import { TEXTOS_AULA } from '../aula/textos';
import { leerNotas } from '../bitacora/almacen';
import type { EventosDia, Grafo, Horizonte, MetaExportacion, Universo } from '../datos/tipos';
import { claseSigno, nivel, varPct } from '../lib/formato';
import { citasFicha, FichaEmpresa, GraficaActiva, useFicha } from './Ficha';
import { GrafoCadena, type Seleccion } from './GrafoCadena';
import { citasMapa, EscalaColor, MapaCalorCuerpo, SelectorHorizonte, TOPE_HORIZONTE } from './MapaCalor';
import { citasQueMovio, eventosDeHoy, TarjetaEvento } from './QueMovio';
import { RiesgoCompacto } from './RiesgoCompacto';
import { ListaVigilancia, useListaVigilancia, useSeries } from './Vigilancia';
import { datoVivo, EtiquetaVivo, useVivo } from '../vivo/contextoVivo';

/** Orden en que rota el Aula guía cuando Kike no está interactuando. */
const ROTACION = ['muro', 'mapa', 'ficha', 'quemovio', 'grafo', 'riesgo', 'vigilancia'] as const;
const SEG_ROTACION = 25;
const SEG_QUIETO = 30;

function Zona({ id, children }: { id: string; children: ReactNode }) {
  return <PanelActivo.Provider value={id}>{children}</PanelActivo.Provider>;
}

function MapaMuro({ u, horizonte }: { u: Universo; horizonte: Horizonte }) {
  useCitas(citasMapa(u, 'nucleo', horizonte));
  return <MapaCalorCuerpo u={u} filtro="nucleo" horizonte={horizonte} clase="llena" />;
}

function VigilanciaMuro({ u }: { u: Universo }) {
  const [lista] = useListaVigilancia();
  const series = useSeries(lista);
  useCitas([{ etiqueta: 'Tickers vigilados', valor: lista.join(', '), origen: 'localStorage · eslabon.vigilancia.v1' }]);
  return <Carga estado={series}>{(s) => <ListaVigilancia tickers={lista} series={s} u={u} compacta />}</Carga>;
}

function FichaMuro({ ticker }: { ticker: string }) {
  const d = useFicha(ticker);
  useCitas(d.datos ? citasFicha(d.datos, ticker) : null);
  return <Carga estado={d}>{(x) => <FichaEmpresa ticker={ticker} d={x} />}</Carga>;
}

function GrafoMuro({ g, u, evento, ticker }: { g: Grafo; u: Universo; evento: EventosDia['eventos'][number] | null; ticker: string; }) {
  const [, setTicker] = useTicker();
  const porTicker = useMemo(() => new Map(u.instrumentos.map((i) => [i.ticker, i])), [u]);
  const aristas = useMemo(() => g.aristas.filter((a) => a.fecha <= u.sesion), [g, u.sesion]);
  const enGrafo = g.nodos.some((n) => n.id === ticker);
  // Si el ticker activo está en el grafo, se resalta su cadena; si no, la propagación del evento elegido.
  const sel: Seleccion = enGrafo && (!evento || evento.ticker !== ticker) ? { nodo: ticker } : {};
  useCitas([
    { etiqueta: 'Grafo', valor: `${aristas.length} aristas curadas`, origen: `${g.meta.origen} · investigacion/12 §C.3` },
    sel.nodo ? { etiqueta: 'Resaltado', valor: `cadena de ${ticker}`, origen: 'predecesores (aguas arriba) y sucesores (aguas abajo)' } : { etiqueta: 'Resaltado', valor: evento ? `propagación de ${evento.ticker}` : 'ninguno', origen: 'eventos (SIMULADO)' },
  ]);
  return (
    <GrafoCadena
      g={g}
      porTicker={porTicker}
      aristas={aristas}
      seleccion={sel}
      alSeleccionar={(s) => s.nodo && porTicker.get(s.nodo)?.precio != null && setTicker(s.nodo)}
      evento={sel.nodo ? null : evento}
      clase="llena"
    />
  );
}

function EventosMuro({ ev, eventoId, elegir }: { ev: EventosDia; eventoId: string; elegir: (id: string, t: string) => void }) {
  const e = ev.eventos.find((x) => x.id === eventoId) ?? null;
  useCitas(citasQueMovio(ev, e));
  return (
    <>
      {eventosDeHoy(ev).map((x) => <TarjetaEvento key={x.id} e={x} activo={x.id === eventoId} alElegir={() => elegir(x.id, x.ticker)} compacta />)}
    </>
  );
}

/** Aula guía del muro: explica el panel enfocado (o rota sola) y deja anotar en la bitácora. */
function AulaGuia({ foco, rotando, alternarRotacion }: { foco: string; rotando: boolean; alternarRotacion: () => void }) {
  const t = TEXTOS_AULA[foco] ?? TEXTOS_AULA.muro;
  const citas = useCitasAula(foco);
  return (
    <section className="guia" aria-label="Aula guía" aria-live="polite">
      <div className="guia-cab">
        <span className="luz viva" />
        <span className="et">Aula · guía</span>
        <h2>{t.titulo}</h2>
        <span style={{ flex: 1 }} />
        <span className="tenue" style={{ font: '0.72rem var(--mono)' }}>{rotando ? `rota cada ${SEG_ROTACION} s · pasa el mouse por un panel` : 'en pausa'}</span>
        <button className="btn chico" onClick={alternarRotacion} title="Pausar o reanudar la rotación (tecla A)">{rotando ? 'pausar' : 'reanudar'}</button>
      </div>
      <div className="guia-cuerpo">
        <div><h3>Qué estás viendo</h3><p>{t.queMuestra}</p></div>
        <div><h3>Por qué importa</h3><p>{t.porQueImporta}</p></div>
        <div>
          <h3>Qué medimos</h3><p>{t.queMedimos}</p>
          {citas.slice(0, 2).map((c) => <div key={c.etiqueta} className="cita" style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }} title={c.origen}>{c.etiqueta}: <b>{c.valor}</b> <code>← {c.origen}</code></div>)}
        </div>
        <div><h3>Cómo leerlo</h3><p>{t.comoLeerlo[0]}</p></div>
        <div>
          <h3>Qué te sugiero observar a ti</h3>
          <ul className="observa" style={{ margin: 0 }}>
            {t.observaTu.slice(0, 2).map((x) => <li key={x}><span style={{ fontSize: '0.88rem' }}>{x}</span><BotonAnotar panel={foco} texto={x} /></li>)}
          </ul>
        </div>
      </div>
    </section>
  );
}

function BitacoraMini({ vuelta, irABitacora }: { vuelta: number; irABitacora?: () => void }) {
  const [, anotar] = useBitacoraRapida();
  const [ticker] = useTicker();
  const notas = useMemo(() => leerNotas().slice(0, 6), [vuelta]);
  return (
    <Caja titulo={`Bitácora · ${notas.length ? 'últimas notas' : 'vacía'}`} clase="ambar">
      <div className="bit-rapida">
        <ul>
          {notas.length === 0 && <li>Sin notas. Usa «anotar» en la guía o el botón de abajo.</li>}
          {notas.map((n) => <li key={n.id}><span className="tenue">{n.fechaObservacion}</span> {n.observacion.slice(0, 110)}</li>)}
        </ul>
        <div style={{ display: 'flex', gap: '0.4rem' }}>
          <button className="btn primario chico" onClick={() => anotar({ observacion: '[Muro] ', tickers: ticker, origen: 'muro' })}>Nueva nota</button>
          {irABitacora && <button className="btn chico" onClick={irABitacora}>Abrir bitácora</button>}
        </div>
      </div>
    </Caja>
  );
}

export function Muro({ salir, reloj, metaDatos = null, irABitacora, vueltaNotas }: {
  salir?: () => void; reloj: ReactNode; metaDatos?: MetaExportacion | null; irABitacora?: () => void; vueltaNotas: number;
}) {
  const [ticker] = useTicker();
  const [, setTicker] = useTicker();
  const u = useDatos((c) => c.universo());
  const g = useDatos((c) => c.grafo());
  const ev = useDatos((c) => c.eventos());
  const [eventoId, setEventoId] = useState('');
  const [foco, setFoco] = useState<string>('muro');
  const [rotando, setRotando] = useState(true);
  const [horizonte, setHorizonte] = useState<Horizonte>('1d');
  const ultimaInteraccion = useRef(0);

  useEffect(() => {
    if (!eventoId && ev.datos) setEventoId(eventosDeHoy(ev.datos)[0]?.id ?? '');
  }, [ev.datos, eventoId]);

  // Rotación del Aula guía cuando no hay interacción reciente.
  useEffect(() => {
    if (!rotando) return;
    const t = setInterval(() => {
      if (Date.now() - ultimaInteraccion.current < SEG_QUIETO * 1000) return;
      setFoco((f) => ROTACION[(ROTACION.indexOf(f as (typeof ROTACION)[number]) + 1) % ROTACION.length]);
    }, SEG_ROTACION * 1000);
    return () => clearInterval(t);
  }, [rotando]);

  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) return;
      if (e.key.toLowerCase() === 'a' && !e.ctrlKey && !e.metaKey && !e.altKey) setRotando((r) => !r);
    };
    window.addEventListener('keydown', tecla);
    return () => window.removeEventListener('keydown', tecla);
  }, []);

  const enfocar = (id: string) => () => {
    ultimaInteraccion.current = Date.now();
    setFoco(id);
  };
  const inst = u.datos?.instrumentos.find((i) => i.ticker === ticker);
  const vivo = useVivo();
  const instVivo = datoVivo(vivo, u.datos, inst);
  const evento = ev.datos?.eventos.find((x) => x.id === eventoId) ?? null;

  return (
    <div className="muro">
      <Banner meta={metaDatos} />
      <div className="barra-sup">
        <span className="marca">ESLABÓN<small>muro · cadena de la IA</small></span>
        <ChipFuente />
        <Frescura meta={metaDatos} />
        <span className="chip neutro">modo paper</span>
        {inst && (
          <span className="fuerte" style={{ letterSpacing: '0.08em' }}>
            <span className="cian">{ticker}</span> {nivel(instVivo ? instVivo.precio : inst.precio, u.datos?.unidadPrecio)} <span className={claseSigno(instVivo ? instVivo.variacionPct : inst.variacionPct)}>{varPct(instVivo ? instVivo.variacionPct : inst.variacionPct)}</span>
          </span>
        )}
        <span className="espacio" />
        <MacroMini />
        <span className="teclas">clic en el mapa = ticker activo · A guía · M/Esc salir</span>
        {reloj}
        {salir && <button className="btn primario" onClick={salir} title="Salir del muro (M o Esc)">Salir del muro</button>}
      </div>
      <Cinta />
      <Carga estado={u}>
        {(uu) => (
          <div className="muro-cuerpo">
            <div className="muro-col izq">
              <Caja titulo="Mapa de calor · núcleo" extra={<><ChipSimulado meta={uu.meta} /><SelectorHorizonte u={uu} valor={horizonte} cambiar={setHorizonte} /><EscalaColor tope={TOPE_HORIZONTE[horizonte]} /></>} sinRelleno clase={foco === 'mapa' ? 'enfocada' : ''} alEnfocar={enfocar('mapa')}>
                <Zona id="mapa"><MapaMuro u={uu} horizonte={horizonte} /></Zona>
              </Caja>
              <Caja titulo="Vigilancia" extra={<><ChipSimulado meta={uu.meta} /><EtiquetaVivo u={uu} /></>} clase={foco === 'vigilancia' ? 'enfocada' : ''} alEnfocar={enfocar('vigilancia')}>
                <Zona id="vigilancia"><VigilanciaMuro u={uu} /></Zona>
              </Caja>
            </div>
            <div className="muro-col centro">
              <Caja titulo={`${ticker} · gráfica rica`} extra={<ChipDe key={ticker} cargar={(c) => c.velas(ticker)} />} sinRelleno clase={foco === 'ficha' ? 'enfocada' : ''} alEnfocar={enfocar('ficha')}>
                <GraficaActiva ticker={ticker} clase="llena" />
              </Caja>
              <Caja titulo="Ficha" extra={<ChipDe key={ticker} cargar={(c) => c.velas(ticker)} />} clase={foco === 'ficha' ? 'enfocada' : ''} alEnfocar={enfocar('ficha')}>
                <Zona id="ficha"><FichaMuro ticker={ticker} /></Zona>
              </Caja>
            </div>
            <div className="muro-col der">
              <Caja titulo="Riesgo" extra={<ChipDe cargar={(c) => c.riesgo()} />} clase={foco === 'riesgo' ? 'enfocada' : ''} alEnfocar={enfocar('riesgo')}>
                <Zona id="riesgo"><RiesgoCompacto /></Zona>
              </Caja>
              <Caja titulo="Grafo · propagación" extra={<><ChipDe cargar={(c) => c.grafo()} />{!uu.meta.simulado && <span className="chip bien" title={uu.meta.origen}>✓ variaciones reales</span>}</>} sinRelleno clase={foco === 'grafo' ? 'enfocada' : ''} alEnfocar={enfocar('grafo')}>
                <Zona id="grafo">{g.datos ? <GrafoMuro g={g.datos} u={uu} evento={evento} ticker={ticker} /> : <div className="cargando">cargando…</div>}</Zona>
              </Caja>
              <Caja titulo="Qué movió hoy" extra={<ChipDe cargar={(c) => c.eventos()} />} clase={foco === 'quemovio' ? 'enfocada' : ''} alEnfocar={enfocar('quemovio')}>
                <Zona id="quemovio">
                  {ev.datos ? <EventosMuro ev={ev.datos} eventoId={eventoId} elegir={(id, t) => { setEventoId(id); setTicker(t); }} /> : <div className="cargando">cargando…</div>}
                </Zona>
              </Caja>
            </div>
          </div>
        )}
      </Carga>
      <div className="muro-pie">
        <AulaGuia foco={foco} rotando={rotando} alternarRotacion={() => setRotando((r) => !r)} />
        <BitacoraMini vuelta={vueltaNotas} irABitacora={irABitacora} />
      </div>
    </div>
  );
}
