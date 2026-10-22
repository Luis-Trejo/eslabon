"""Interfaz de fuentes de barras diarias crudas + acciones corporativas (el ajuste lo hacemos nosotros).

Formato común (DataFrame "largo"):
- `barras_crudas`: columnas `fecha` (datetime64, sesión), `simbolo`, `apertura`, `maximo`, `minimo`, `cierre`,
  `volumen`. Precios **sin ajustar** (los que se vieron ese día).
- `acciones_corporativas`: columnas `fecha` (fecha ex), `simbolo`, `split` (acciones nuevas por cada vieja; 1 = sin
  split) y `dividendo` (monto en efectivo por acción, ya en términos post-split de esa fecha; 0 = sin dividendo).

Las credenciales solo se leen de variables de entorno y nunca se imprimen (regla dura 2). Las implementaciones reales
(Tiingo, Alpaca) quedan definidas pero sin llamadas: llegan en la rebanada 0 cuando existan las llaves.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Iterable, Mapping

import pandas as pd

COLUMNAS_BARRAS = ["fecha", "simbolo", "apertura", "maximo", "minimo", "cierre", "volumen"]
COLUMNAS_ACCIONES = ["fecha", "simbolo", "split", "dividendo"]


class SinCredenciales(RuntimeError):
    """Falta una variable de entorno con credenciales. El mensaje dice cuál, nunca su valor."""


class FuenteBarras(ABC):
    """Fuente de barras diarias crudas y acciones corporativas."""

    nombre: str = "abstracta"

    @abstractmethod
    def barras_crudas(self, simbolos: Iterable[str], inicio: str | pd.Timestamp, fin: str | pd.Timestamp) -> pd.DataFrame:
        """Barras diarias SIN ajustar en el formato de `COLUMNAS_BARRAS`."""

    @abstractmethod
    def acciones_corporativas(
        self, simbolos: Iterable[str], inicio: str | pd.Timestamp, fin: str | pd.Timestamp
    ) -> pd.DataFrame:
        """Splits y dividendos por fecha ex en el formato de `COLUMNAS_ACCIONES`."""


def _lee_credenciales(variables: Iterable[str], fuente: str, entorno: Mapping[str, str] | None) -> dict[str, str]:
    entorno = os.environ if entorno is None else entorno
    faltan = [v for v in variables if not str(entorno.get(v, "")).strip()]
    if faltan:
        raise SinCredenciales(
            f"{fuente}: faltan las variables de entorno {', '.join(faltan)}. "
            "Ponlas en la sesión o en SSM Parameter Store; nunca en archivos ni en git."
        )
    return {v: entorno[v] for v in variables}


class FuenteTiingo(FuenteBarras):
    """Tiingo EOD (`/tiingo/daily/<ticker>/prices`): trae precios crudos más `divCash` y `splitFactor`, justo lo que
    necesita el ajuste propio. Pendiente de implementar (rebanada 0, requiere la llave de Kike)."""

    nombre = "tiingo"
    VARIABLE = "TIINGO_API_KEY"

    def __init__(self, entorno: Mapping[str, str] | None = None):
        self._llave = _lee_credenciales([self.VARIABLE], self.nombre, entorno)[self.VARIABLE]

    def __repr__(self) -> str:  # nunca mostrar la llave
        return "FuenteTiingo(llave=***)"

    def barras_crudas(self, simbolos, inicio, fin) -> pd.DataFrame:
        raise NotImplementedError("FuenteTiingo.barras_crudas: pendiente (rebanada 0)")

    def acciones_corporativas(self, simbolos, inicio, fin) -> pd.DataFrame:
        raise NotImplementedError("FuenteTiingo.acciones_corporativas: pendiente (rebanada 0)")


class FuenteAlpaca(FuenteBarras):
    """Alpaca Market Data (`/v2/stocks/bars` con `adjustment=raw` y `/v1/corporate-actions`). Usa los nombres de
    variable estándar del SDK de Alpaca. Pendiente de implementar (requiere la cuenta paper de Kike)."""

    nombre = "alpaca"
    VARIABLES = ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY")

    def __init__(self, entorno: Mapping[str, str] | None = None):
        cred = _lee_credenciales(self.VARIABLES, self.nombre, entorno)
        self._id, self._secreto = cred[self.VARIABLES[0]], cred[self.VARIABLES[1]]

    def __repr__(self) -> str:
        return "FuenteAlpaca(llaves=***)"

    def barras_crudas(self, simbolos, inicio, fin) -> pd.DataFrame:
        raise NotImplementedError("FuenteAlpaca.barras_crudas: pendiente (rebanada 0/2)")

    def acciones_corporativas(self, simbolos, inicio, fin) -> pd.DataFrame:
        raise NotImplementedError("FuenteAlpaca.acciones_corporativas: pendiente (rebanada 0/2)")
