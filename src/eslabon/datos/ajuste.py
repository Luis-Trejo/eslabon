"""Ajuste propio por splits y dividendos (rendimiento total, hacia atrás) y validación básica de barras.

Factor de una fecha ex `e` con split `r` (acciones nuevas por vieja) y dividendo `d` (por acción nueva):

    f_e = 1 / (r * (1 + d / cierre_e))

así el rendimiento ajustado del día ex es `r * (cierre_e + d) / cierre_{e-1}` (lo que ganó quien tenía la acción).
El factor acumulado de la fecha `s` es el producto de `f_e` para toda `e > s` (el último día vale 1).

Point-in-time: el nivel ajustado depende de acciones futuras, pero las razones entre fechas `<= t` no. La vista de
`Panel.vista(t)` reescala para que el ajuste use solo acciones con fecha `<= t` (ver `panel.py`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def validar_barras(barras: pd.DataFrame) -> None:
    """Falla ruidoso si hay duplicados, precios no positivos o máximos/mínimos incoherentes."""
    faltan = {"fecha", "simbolo", "apertura", "maximo", "minimo", "cierre"} - set(barras.columns)
    if faltan:
        raise ValueError(f"faltan columnas en las barras: {sorted(faltan)}")
    dup = barras.duplicated(["fecha", "simbolo"])
    if dup.any():
        raise ValueError(f"barras duplicadas: {barras.loc[dup, ['fecha', 'simbolo']].head().to_dict('records')}")
    precios = barras[["apertura", "maximo", "minimo", "cierre"]].to_numpy(dtype=float)
    if not np.all(np.isfinite(precios)) or np.any(precios <= 0):
        raise ValueError("hay precios no finitos o no positivos en las barras")
    tol = 1e-9
    o, h, l, c = precios.T
    if np.any(h < np.maximum(o, c) - tol) or np.any(l > np.minimum(o, c) + tol):
        raise ValueError("hay barras con máximo < max(apertura, cierre) o mínimo > min(apertura, cierre)")


def factores_dia(cierre: pd.DataFrame, split: pd.DataFrame, dividendo: pd.DataFrame) -> pd.DataFrame:
    """`f_e` por fecha y símbolo (1 donde no hay acción corporativa o no hay precio)."""
    r = split.reindex_like(cierre).fillna(1.0)
    d = dividendo.reindex_like(cierre).fillna(0.0)
    if (r <= 0).any().any():
        raise ValueError("hay splits con razón no positiva")
    if (d < 0).any().any():
        raise ValueError("hay dividendos negativos")
    with np.errstate(divide="ignore", invalid="ignore"):
        f = 1.0 / (r * (1.0 + d / cierre))
    return f.where(cierre.notna() & np.isfinite(f), 1.0)


def factores_acumulados(cierre: pd.DataFrame, split: pd.DataFrame, dividendo: pd.DataFrame) -> pd.DataFrame:
    """F(s) = producto de f_e para e > s. Último día = 1."""
    f = factores_dia(cierre, split, dividendo)
    hasta_el_final = f.iloc[::-1].cumprod().iloc[::-1]  # producto en [s, fin]
    return hasta_el_final.shift(-1).fillna(1.0)


def ajustar(cierre: pd.DataFrame, split: pd.DataFrame, dividendo: pd.DataFrame) -> pd.DataFrame:
    """Precios de cierre ajustados por rendimiento total (hacia atrás)."""
    return cierre * factores_acumulados(cierre, split, dividendo)
