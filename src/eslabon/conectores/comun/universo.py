"""Universo de ingesta de la etapa 1 (`config/universo_etapa1.json`).

En Lambda el archivo no viaja en el zip: Terraform lo lee y pasa una versión compacta en la variable
`ESLABON_UNIVERSO` (`{"version", "historico_desde", "diario": [...], "minuto": [...]}`), así el universo que corre
es exactamente el versionado en git y cambiarlo pasa por un plan revisado. En local se lee el archivo.

Ojo (D-019): el universo v0 tiene sesgo de selección; sirve para ingesta, no para elegir qué probar.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

RUTA_POR_DEFECTO = Path(__file__).resolve().parents[4] / "config" / "universo_etapa1.json"
_TICKER = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")


@dataclass(frozen=True)
class Universo:
    version: str
    historico_desde: str
    diario: tuple[str, ...]
    minuto: tuple[str, ...]


def _validar(tickers) -> tuple[str, ...]:
    vistos: list[str] = []
    for t in tickers:
        t = str(t).strip().upper()
        if not _TICKER.match(t):
            raise ValueError(f"ticker inválido en el universo: {t!r}")
        if t not in vistos:
            vistos.append(t)
    return tuple(vistos)


def desde_config(datos: dict) -> Universo:
    """Del archivo completo (con grupos y advertencias) al universo compacto."""
    diario = [x["ticker"] for grupo in datos["grupos"].values() for x in grupo]
    return Universo(
        version=str(datos["version"]),
        historico_desde=str(datos["historico_desde"]),
        diario=_validar(diario),
        minuto=_validar(datos.get("minuto", [])),
    )


def compacto(u: Universo) -> str:
    return json.dumps(
        {"version": u.version, "historico_desde": u.historico_desde, "diario": list(u.diario), "minuto": list(u.minuto)},
        separators=(",", ":"),
    )


def cargar(ruta: Path | None = None, entorno: Mapping[str, str] | None = None) -> Universo:
    entorno = os.environ if entorno is None else entorno
    en_variable = str(entorno.get("ESLABON_UNIVERSO", "")).strip()
    if en_variable:
        d = json.loads(en_variable)
        return Universo(
            version=str(d["version"]),
            historico_desde=str(d["historico_desde"]),
            diario=_validar(d["diario"]),
            minuto=_validar(d.get("minuto", [])),
        )
    ruta = ruta or RUTA_POR_DEFECTO
    return desde_config(json.loads(Path(ruta).read_text(encoding="utf-8")))


def para_alpaca(ticker: str) -> str:
    """Alpaca usa punto para clases de acciones (BRK.B)."""
    return ticker.replace("-", ".")


def para_tiingo(ticker: str) -> str:
    """Tiingo usa guion para clases de acciones (BRK-B)."""
    return ticker.replace(".", "-")


def trozos(seq, n: int) -> list[list]:
    seq = list(seq)
    return [seq[i : i + n] for i in range(0, len(seq), n)]
