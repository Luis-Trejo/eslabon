import { useBitacoraRapida, useCitasAula, useTicker } from '../contexto';
import { TEXTOS_AULA, type TextoAula } from './textos';

/** Botón que precarga una observación en la bitácora rápida (F14). */
export function BotonAnotar({ panel, texto }: { panel: string; texto: string }) {
  const [, anotar] = useBitacoraRapida();
  const [ticker] = useTicker();
  return (
    <button
      className="btn chico"
      onClick={() => anotar({ observacion: `[${TEXTOS_AULA[panel]?.titulo ?? panel}] ${texto}\nLo que vi: `, tickers: ticker, origen: panel })}
      title="Anotar en la bitácora (precarga la observación)"
    >
      anotar
    </button>
  );
}

/** Bloque común de la guía: qué muestra / por qué importa / qué medimos / qué observar tú. */
export function GuiaTexto({ panel, t }: { panel: string; t: TextoAula }) {
  return (
    <>
      <h3 style={{ marginTop: 0 }}>Qué muestra</h3>
      <p>{t.queMuestra}</p>
      <h3>Por qué importa</h3>
      <p>{t.porQueImporta}</p>
      <h3>Qué medimos (ganancia y riesgo)</h3>
      <p>{t.queMedimos}</p>
      <h3>Qué te sugiero observar a ti</h3>
      <ul className="observa">
        {t.observaTu.map((x) => (
          <li key={x}><span>{x}</span><BotonAnotar panel={panel} texto={x} /></li>
        ))}
      </ul>
    </>
  );
}

/** Panel lateral del tutor (F13): de solo lectura, explica el panel activo y cita de dónde sale cada número. */
export function Aula({ panel, abierta, alternar }: { panel: string; abierta: boolean; alternar: () => void }) {
  const citas = useCitasAula(panel);
  const [, anotar] = useBitacoraRapida();
  const [ticker] = useTicker();
  const t = TEXTOS_AULA[panel];
  if (!abierta) {
    return (
      <aside className="aula cerrada" aria-label="Aula (cerrada)">
        <button className="btn" style={{ margin: '0.3rem', writingMode: 'vertical-rl', padding: '0.6rem 0.3rem' }} onClick={alternar} title="Abrir Aula (tecla A)">
          Aula ‹
        </button>
      </aside>
    );
  }
  return (
    <aside className="aula" aria-label="Aula: tutor del panel activo">
      <div className="cab">
        <span><span className="luz viva" style={{ marginRight: '0.5rem' }} />Aula · guía</span>
        <button className="btn chico" onClick={alternar} title="Cerrar Aula (tecla A)">›</button>
      </div>
      <div className="cuerpo-aula">
        {t ? (
          <>
            <h2>{t.titulo}</h2>
            <GuiaTexto panel={panel} t={t} />
            <h3>Cómo leerlo</h3>
            <ul>{t.comoLeerlo.map((x) => <li key={x}>{x}</li>)}</ul>
            {t.ojo && <p className="chip aviso" style={{ whiteSpace: 'normal', lineHeight: 1.4, padding: '0.3rem 0.5rem', textTransform: 'none', letterSpacing: 0, borderRadius: '0.5rem' }}>▲ {t.ojo}</p>}
            <h3>Números en pantalla y su origen</h3>
            {citas.length === 0 ? (
              <p className="tenue">Este panel no publicó cifras.</p>
            ) : (
              <ul>
                {citas.map((c) => (
                  <li key={c.etiqueta} className="cita">
                    {c.etiqueta}: <b>{c.valor}</b>
                    <br />
                    <code>← {c.origen}</code>
                  </li>
                ))}
              </ul>
            )}
            <h3>De dónde sale</h3>
            <ul>{t.deDondeSale.map((x) => <li key={x} className="cita">{x}</li>)}</ul>
            <button className="btn primario" onClick={() => anotar({ observacion: `[${t.titulo}] `, tickers: ticker, origen: panel })}>Anotar observación libre</button>
          </>
        ) : (
          <p className="tenue">Sin texto para este panel.</p>
        )}
        <div className="llm-futuro">
          <b>Tutor con LLM: pendiente.</b> Aquí vivirá la conversación con el tutor (Bedrock / API de Anthropic, F13). Reglas: solo usa datos
          del sistema, cita de dónde sale cada número, dice "no hay dato" cuando no lo hay, es educativo y no asesoría. Hoy no se manda nada a
          ningún servicio.
          <textarea disabled rows={2} placeholder="(deshabilitado) pregúntale al tutor por qué se movió algo…" aria-label="Pregunta al tutor (deshabilitado)" />
        </div>
        <p className="nota">Educativo, no asesoría. Sin botón de operar.</p>
      </div>
    </aside>
  );
}
