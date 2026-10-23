import type { ReactNode } from 'react';
import type { Estado } from '../contexto';
import type { Meta } from '../datos/tipos';
import { pct } from '../lib/formato';

export function Caja({ titulo, extra, children, clase = '', sinRelleno = false, alEnfocar }: {
  titulo: ReactNode; extra?: ReactNode; children: ReactNode; clase?: string; sinRelleno?: boolean;
  /** En el muro: avisa que Kike está mirando este panel (el Aula guía lo explica). */
  alEnfocar?: () => void;
}) {
  return (
    <section className={`caja ${clase}`} onPointerEnter={alEnfocar} onFocus={alEnfocar}>
      <header>
        <span className="tit">{titulo}</span>
        {extra && <span className="extra">{extra}</span>}
      </header>
      <div className={`contenido ${sinRelleno ? 'sin-relleno' : ''}`}>{children}</div>
    </section>
  );
}

/** Encabezado de vista: título HUD + chips. */
export function TituloVista({ titulo, children }: { titulo: string; children?: ReactNode }) {
  return (
    <div className="titulo-vista">
      <h1>{titulo}</h1>
      {children}
    </div>
  );
}

/** Marca visible de dato simulado; el title explica de dónde sale. */
export function ChipSimulado({ meta }: { meta?: Meta }) {
  if (meta && !meta.simulado) return <span className="chip bien" title={meta.origen}>✓ real</span>;
  return (
    <span className="chip simulado" title={meta ? `${meta.origen} — ${meta.nota ?? ''}` : 'Dato simulado'}>
      ◆ SIMULADO
    </span>
  );
}

const ICONO = { bien: '●', aviso: '▲', serio: '◆', critico: '■', neutro: '○' } as const;
export type Tono = keyof typeof ICONO;

/** Estado con icono + texto (nunca solo color). */
export function Estatus({ tono, children }: { tono: Tono; children: ReactNode }) {
  return (
    <span className={`chip ${tono}`}>
      <span aria-hidden="true">{ICONO[tono]}</span>
      {children}
    </span>
  );
}

export function Carga<T>({ estado, children }: { estado: Estado<T>; children: (d: T) => ReactNode }) {
  if (estado.error) return <div className="error" role="alert">Error: {estado.error}</div>;
  if (!estado.datos) return <div className="cargando">cargando…</div>;
  return <>{children(estado.datos)}</>;
}

export function Kpi({ etiqueta, valor, sub, clase = '' }: { etiqueta: string; valor: ReactNode; sub?: ReactNode; clase?: string }) {
  return (
    <div className="caja kpi c3">
      <div className="etq">{etiqueta}</div>
      <div className={`val ${clase}`}>{valor}</div>
      {sub && <div className="sub">{sub}</div>}
    </div>
  );
}

/** Barra de exposición contra su tope (línea blanca = tope). Escala fija 0-100 % del capital. */
export function Medidor({ nombre, peso, tope, escala = 1 }: { nombre: string; peso: number; tope: number; escala?: number }) {
  const uso = tope > 0 ? peso / tope : 0;
  const clase = uso > 1 ? 'excede' : uso >= 0.9 ? 'cerca' : '';
  const ancho = Math.min(100, (peso / escala) * 100);
  return (
    <div className="medidor" title={`${nombre}: ${pct(peso, 2)} de ${pct(tope, 0)} (uso ${pct(uso, 0)})`}>
      <span>{nombre}</span>
      <div className="pista" role="meter" aria-valuemin={0} aria-valuemax={escala * 100} aria-valuenow={Math.round(peso * 1000) / 10} aria-label={nombre}>
        <div className={`relleno ${clase}`} style={{ width: `${ancho}%` }} />
        <div className="tope" style={{ left: `${Math.min(100, (tope / escala) * 100)}%` }} />
      </div>
      <span className="v">
        {pct(peso, 1)} / {pct(tope, 0)} {uso > 1 ? '■' : uso >= 0.9 ? '▲' : ''}
      </span>
    </div>
  );
}
