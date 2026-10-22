import { useCitasAula } from '../contexto';
import { TEXTOS_AULA } from './textos';

/** Panel lateral del tutor (F13): de solo lectura, explica el panel activo y cita de dónde sale cada número. */
export function Aula({ panel, abierta, alternar }: { panel: string; abierta: boolean; alternar: () => void }) {
  const citas = useCitasAula(panel);
  const t = TEXTOS_AULA[panel];
  if (!abierta) {
    return (
      <aside className="aula cerrada" aria-label="Aula (cerrada)">
        <button className="btn" style={{ margin: 4, writingMode: 'vertical-rl', padding: '8px 4px' }} onClick={alternar} title="Abrir Aula (tecla A)">
          Aula ‹
        </button>
      </aside>
    );
  }
  return (
    <aside className="aula" aria-label="Aula: tutor del panel activo">
      <div className="cab">
        <span>Aula · tutor</span>
        <button className="btn" onClick={alternar} title="Cerrar Aula (tecla A)">›</button>
      </div>
      <div className="cuerpo-aula">
        {t ? (
          <>
            <h3 style={{ marginTop: 0 }}>{t.titulo}</h3>
            <p>{t.queVes}</p>
            <h3>Cómo leerlo</h3>
            <ul>{t.comoLeerlo.map((x) => <li key={x}>{x}</li>)}</ul>
            {t.ojo && <p className="chip aviso" style={{ whiteSpace: 'normal', lineHeight: 1.4, padding: '4px 6px', textTransform: 'none', letterSpacing: 0 }}>▲ {t.ojo}</p>}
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
          </>
        ) : (
          <p className="tenue">Sin texto para este panel.</p>
        )}
        <div className="llm-futuro">
          <b>Tutor con LLM: pendiente.</b> Aquí vivirá la conversación con el tutor (Bedrock / API de Anthropic, F13). Reglas: solo usa datos
          del sistema, cita de dónde sale cada número, dice "no hay dato" cuando no lo hay, es educativo y no asesoría. Hoy no se envía nada a
          ningún servicio.
          <textarea disabled rows={2} placeholder="(deshabilitado) pregúntale al tutor por qué se movió algo…" aria-label="Pregunta al tutor (deshabilitado)" />
        </div>
        <p className="nota">Educativo, no asesoría. Sin botón de operar.</p>
      </div>
    </aside>
  );
}
