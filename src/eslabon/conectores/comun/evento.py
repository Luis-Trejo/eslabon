"""Interpretación del evento de las Lambdas de conectores (común a Alpaca y Tiingo).

Evento (todo opcional):

    {"modo": "diario" | "historico",
     "fecha": "AAAA-MM-DD",            # diario: sesión a capturar (por defecto, hoy en Nueva York)
     "desde": "AAAA-MM-DD",            # histórico: por defecto `historico_desde` del universo
     "hasta": "AAAA-MM-DD",            # histórico: por defecto ayer en Nueva York (se fija al crear el trabajo)
     "datasets": ["barras_1d", ...],
     "simbolos": ["SPY", ...],         # reemplaza al universo (cargas puntuales)
     "trabajo": "id"}                  # reanudar un trabajo específico

Identificadores de trabajo estables: `diario-<fecha>` y `historico-<desde>-<versión del universo>[-<datasets>]`.
El plan (items, `hasta`) se fija la primera vez y se guarda en el estado; reinvocar con el mismo id reanuda.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

from eslabon.conectores.comun import fechas
from eslabon.conectores.comun.universo import Universo

_ID = re.compile(r"^[A-Za-z0-9_.,\-]{1,120}$")


@dataclass(frozen=True)
class Peticion:
    modo: str
    trabajo: str
    desde: dt.date
    hasta: dt.date
    datasets: tuple[str, ...]
    simbolos: list[str] | None


def interpretar(evento, universo: Universo, ahora: dt.datetime, datasets_validos: tuple[str, ...]) -> Peticion:
    evento = evento if isinstance(evento, dict) else {}
    modo = evento.get("modo", "diario")
    if modo not in ("diario", "historico"):
        raise ValueError("modo debe ser 'diario' o 'historico'")
    datasets = tuple(evento.get("datasets") or datasets_validos)
    desconocidos = sorted(set(datasets) - set(datasets_validos))
    if desconocidos:
        raise ValueError(f"datasets desconocidos: {desconocidos}")
    simbolos = evento.get("simbolos")
    if simbolos is not None and (not isinstance(simbolos, list) or not all(isinstance(s, str) for s in simbolos)):
        raise ValueError("'simbolos' debe ser una lista de tickers")
    hoy_et = fechas.fecha_et(ahora)
    if modo == "diario":
        fecha = fechas.parse_fecha(evento["fecha"]) if evento.get("fecha") else hoy_et
        desde = hasta = fecha
        trabajo = f"diario-{fecha}"
    else:
        desde = fechas.parse_fecha(evento.get("desde") or universo.historico_desde)
        hasta = fechas.parse_fecha(evento["hasta"]) if evento.get("hasta") else hoy_et - dt.timedelta(days=1)
        if hasta < desde:
            raise ValueError("hasta < desde")
        trabajo = f"historico-{desde}-{universo.version}"
        if evento.get("hasta"):
            trabajo += f"-{hasta}"
    if tuple(sorted(datasets)) != tuple(sorted(datasets_validos)):
        trabajo += "-" + ",".join(datasets)
    if simbolos:
        trabajo += f"-s{len(simbolos)}-" + ",".join(simbolos)[:40]
    trabajo = evento.get("trabajo") or trabajo
    if not _ID.match(trabajo):
        raise ValueError(f"identificador de trabajo inválido: {trabajo!r}")
    return Peticion(modo, trabajo, desde, hasta, datasets, simbolos)
