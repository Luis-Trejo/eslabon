"""Armado de eventos F01 (pre-registro §3): trimestre, acumulado, guía en NT$, sorpresa S y exclusiones.

S = (ingreso acumulado del trimestre hasta el mes m) / (G_q × m/3) − 1, con G_q = punto medio USD × tipo de cambio
supuesto de la misma guía. La guía vigente es la del último reporte trimestral ACEPTADO en EDGAR antes de la apertura
de t0 (9:30 ET; enmienda 1) y debe ser la guía del trimestre q; si no, el evento se excluye con motivo. No hay
sorpresa de respaldo.

Aquí NO se estandariza S. `resumen_entrenamiento` da media/desviación solo con eventos 2016-01..2021-12.
"""

from __future__ import annotations

import datetime as dt
import statistics
from dataclasses import dataclass

from eslabon.experimentos.f01.t0 import APERTURA, TZ_NY

INICIO_ENTRENAMIENTO, FIN_ENTRENAMIENTO = "2016-01", "2021-12"


def trimestre_de(periodo: str) -> tuple[str, int]:
    """'2026-08' -> ('2026Q3', 2)."""
    anio, mes = int(periodo[:4]), int(periodo[5:7])
    q = (mes - 1) // 3 + 1
    return f"{anio}Q{q}", mes - 3 * (q - 1)


def meses_del_trimestre_hasta(periodo: str) -> list[str]:
    anio, mes = int(periodo[:4]), int(periodo[5:7])
    primero = 3 * ((mes - 1) // 3) + 1
    return [f"{anio:04d}-{m:02d}" for m in range(primero, mes + 1)]


@dataclass(frozen=True)
class GuiaTrimestral:
    trimestre: str            # trimestre guiado, p. ej. '2026Q4'
    publicado: dt.datetime      # aceptación en EDGAR (con zona) del 6-K que la contiene
    ingreso_min: float        # miles de millones en `moneda`
    ingreso_max: float
    moneda: str               # 'USD' | 'TWD'
    tipo_cambio: float | None


def guia_ntd_millones(g: GuiaTrimestral) -> float | None:
    """Punto medio en millones de NT$. Solo guías en USD con tipo de cambio (la regla del pre-registro)."""
    if g.moneda != "USD" or not g.tipo_cambio:
        return None
    return (g.ingreso_min + g.ingreso_max) / 2 * g.tipo_cambio * 1000


def sorpresa(acumulado: float, guia_ntd: float, m: int) -> float:
    if m not in (1, 2, 3):
        raise ValueError("m debe ser 1, 2 o 3")
    return acumulado / (guia_ntd * m / 3) - 1


def guia_vigente(guias: list[GuiaTrimestral], t0: dt.date) -> GuiaTrimestral | None:
    apertura = dt.datetime.combine(t0, APERTURA, tzinfo=TZ_NY)
    previas = [g for g in guias if g.publicado < apertura]
    return max(previas, key=lambda g: g.publicado) if previas else None


def construir_eventos(comunicados: dict[str, dict], guias: list[GuiaTrimestral]) -> list[dict]:
    """`comunicados[periodo] = {'ingreso_ntd_millones': float|None, 't0': date|None, 'motivo_sin_t0': str}`."""
    filas = []
    for periodo in sorted(comunicados):
        c = comunicados[periodo]
        trim, m = trimestre_de(periodo)
        fila = {"periodo": periodo, "t0": c.get("t0"), "trimestre": trim, "mes_del_trimestre": m,
                "ingreso_acumulado_trimestre_ntd": None, "guia_trimestre": None, "guia_ntd": None, "S": None,
                "excluido": False, "motivo_exclusion": ""}
        motivos = []
        if c.get("t0") is None:
            motivos.append("sin_fecha" + (f":{c['motivo_sin_t0']}" if c.get("motivo_sin_t0") else ""))
        meses = meses_del_trimestre_hasta(periodo)
        valores = [comunicados.get(p, {}).get("ingreso_ntd_millones") for p in meses]
        if any(v is None for v in valores):
            motivos.append("acumulado_incompleto")
        else:
            fila["ingreso_acumulado_trimestre_ntd"] = round(sum(valores), 3)
        if c.get("t0") is not None:
            g = guia_vigente(guias, c["t0"])
            if g is None:
                motivos.append("sin_guia")
            elif g.trimestre != trim:
                motivos.append(f"sin_guia:vigente_es_de_{g.trimestre}")
            else:
                fila["guia_trimestre"] = g.trimestre
                gn = guia_ntd_millones(g)
                if gn is None:
                    motivos.append("guia_en_NTD_o_sin_tipo_de_cambio(decision_pendiente)")
                else:
                    fila["guia_ntd"] = round(gn, 3)
        if not motivos and fila["ingreso_acumulado_trimestre_ntd"] is not None and fila["guia_ntd"]:
            fila["S"] = round(sorpresa(fila["ingreso_acumulado_trimestre_ntd"], fila["guia_ntd"], m), 6)
        else:
            fila["excluido"] = True
            fila["motivo_exclusion"] = ";".join(motivos) or "sin_datos"
        filas.append(fila)
    return filas


def resumen_entrenamiento(eventos: list[dict]) -> dict:
    s = [e["S"] for e in eventos if e["S"] is not None and INICIO_ENTRENAMIENTO <= e["periodo"] <= FIN_ENTRENAMIENTO]
    return {"n": len(s), "media": statistics.fmean(s) if s else None,
            "desviacion": statistics.stdev(s) if len(s) > 1 else None}
