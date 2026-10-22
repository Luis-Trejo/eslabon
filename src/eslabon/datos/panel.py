"""Panel de barras (formato ancho: índice = sesiones, columnas = símbolos) y la vista point-in-time para estrategias.

El motor nunca le da el `Panel` a una estrategia: le da `Panel.vista(t)`, que solo contiene filas con fecha `<= t` y
precios ajustados usando únicamente las acciones corporativas conocidas hasta `t`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import pandas as pd

from .ajuste import factores_acumulados, validar_barras
from .fuentes import FuenteBarras

CAMPOS_PRECIO = ("apertura", "maximo", "minimo", "cierre")


@dataclass(frozen=True)
class VistaDatos:
    """Lo único que ve una estrategia en `fecha`. Precios ajustados point-in-time; `volumen` y `*_crudo` sin ajustar."""

    fecha: pd.Timestamp
    apertura: pd.DataFrame
    maximo: pd.DataFrame
    minimo: pd.DataFrame
    cierre: pd.DataFrame
    volumen: pd.DataFrame
    cierre_crudo: pd.DataFrame

    @property
    def simbolos(self) -> list[str]:
        return list(self.cierre.columns)

    def rendimientos(self) -> pd.DataFrame:
        """Rendimientos simples diarios de cierre a cierre (ajustados)."""
        return self.cierre.pct_change(fill_method=None)


@dataclass
class Panel:
    apertura: pd.DataFrame
    maximo: pd.DataFrame
    minimo: pd.DataFrame
    cierre: pd.DataFrame
    volumen: pd.DataFrame
    split: pd.DataFrame | None = None
    dividendo: pd.DataFrame | None = None
    factor: pd.DataFrame = field(init=False, repr=False)

    def __post_init__(self) -> None:
        idx, cols = self.cierre.index, self.cierre.columns
        if not idx.is_monotonic_increasing or idx.has_duplicates:
            raise ValueError("el índice de fechas debe ser creciente y sin duplicados")
        for nombre in ("apertura", "maximo", "minimo", "volumen"):
            setattr(self, nombre, getattr(self, nombre).reindex(index=idx, columns=cols))
        self.split = (self.split if self.split is not None else pd.DataFrame(index=idx, columns=cols)).reindex(
            index=idx, columns=cols).astype(float).fillna(1.0)
        self.dividendo = (self.dividendo if self.dividendo is not None else pd.DataFrame(index=idx, columns=cols)
                          ).reindex(index=idx, columns=cols).astype(float).fillna(0.0)
        self.factor = factores_acumulados(self.cierre, self.split, self.dividendo)

    # ------------------------------------------------------------------ construcción
    @classmethod
    def desde_largo(cls, barras: pd.DataFrame, acciones: pd.DataFrame | None = None) -> "Panel":
        validar_barras(barras)
        b = barras.copy()
        b["fecha"] = pd.to_datetime(b["fecha"])
        piv = {c: b.pivot(index="fecha", columns="simbolo", values=c).sort_index()
               for c in (*CAMPOS_PRECIO, "volumen")}
        split = dividendo = None
        if acciones is not None and len(acciones):
            a = acciones.copy()
            a["fecha"] = pd.to_datetime(a["fecha"])
            a = a.groupby(["fecha", "simbolo"], as_index=False).agg({"split": "prod", "dividendo": "sum"})
            split = a.pivot(index="fecha", columns="simbolo", values="split")
            dividendo = a.pivot(index="fecha", columns="simbolo", values="dividendo")
            fuera = set(a["fecha"]) - set(piv["cierre"].index)
            if fuera:
                raise ValueError(f"acciones corporativas en fechas sin sesión: {sorted(fuera)[:5]}")
        return cls(**piv, split=split, dividendo=dividendo)

    @classmethod
    def desde_fuente(cls, fuente: FuenteBarras, simbolos: Iterable[str], inicio, fin) -> "Panel":
        simbolos = list(simbolos)
        return cls.desde_largo(fuente.barras_crudas(simbolos, inicio, fin),
                               fuente.acciones_corporativas(simbolos, inicio, fin))

    # ------------------------------------------------------------------ acceso
    @property
    def fechas(self) -> pd.DatetimeIndex:
        return self.cierre.index

    @property
    def simbolos(self) -> list[str]:
        return list(self.cierre.columns)

    def ajustado(self, campo: str = "cierre") -> pd.DataFrame:
        """Precio ajustado con TODA la historia (para reportes; nunca para decidir)."""
        return getattr(self, campo) * self.factor

    def vista(self, t) -> VistaDatos:
        """Datos con fecha <= t, ajustados solo con acciones corporativas <= t."""
        t = pd.Timestamp(t)
        if t not in self.cierre.index:
            raise KeyError(f"{t.date()} no es una sesión del panel")
        hasta = self.cierre.index[: self.cierre.index.get_loc(t) + 1]
        f = self.factor.loc[hasta]
        f = f / f.iloc[-1]  # reescala: acciones posteriores a t quedan fuera
        ajust = {c: getattr(self, c).loc[hasta] * f for c in CAMPOS_PRECIO}
        return VistaDatos(fecha=t, volumen=self.volumen.loc[hasta].copy(),
                          cierre_crudo=self.cierre.loc[hasta].copy(), **ajust)

    def truncar(self, t) -> "Panel":
        """Panel con las filas <= t (útil para pruebas de point-in-time)."""
        t = pd.Timestamp(t)
        sl = slice(None, t)
        return Panel(apertura=self.apertura.loc[sl], maximo=self.maximo.loc[sl], minimo=self.minimo.loc[sl],
                     cierre=self.cierre.loc[sl], volumen=self.volumen.loc[sl], split=self.split.loc[sl],
                     dividendo=self.dividendo.loc[sl])
