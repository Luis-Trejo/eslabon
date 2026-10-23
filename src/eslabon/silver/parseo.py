"""Parseo de crudos de bronze a filas tipadas (solo biblioteca estándar).

Lo usan `silver.transformar` (Lambda, a Parquet) y `datos.fuentes` (FuenteAlpaca/FuenteTiingo leyendo bronze).

Ticker canónico: el de Alpaca (punto para clases: `BRK.B`); Tiingo usa guion y se normaliza.
Fecha de sesión:
- Alpaca diario: `t` es la medianoche de Nueva York expresada en UTC (`2024-01-03T05:00:00Z`) -> fecha ET.
- Tiingo: `date` es `2024-01-03T00:00:00.000Z` -> los primeros 10 caracteres.

Todo el contenido es dato: solo se leen campos numéricos y fechas conocidos; lo demás va a `detalle` como texto.
"""

from __future__ import annotations

import datetime as dt
import json

from eslabon.conectores.comun.fechas import fecha_et

# (fuente, dataset) que alimentan cada tabla de silver
BARRAS = (("alpaca", "barras_1d"), ("tiingo", "precios_diarios"))
ACCIONES = (("alpaca", "acciones_corporativas"), ("tiingo", "precios_diarios"))

TIPOS_ALPACA = {
    "forward_splits": "split",
    "reverse_splits": "split_inverso",
    "cash_dividends": "dividendo",
}


def ticker_canonico(t: str) -> str:
    return str(t).strip().upper().replace("-", ".")


def _f(x) -> float | None:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def _i(x) -> int | None:
    try:
        return None if x is None else int(round(float(x)))
    except (TypeError, ValueError):
        return None


def _fecha(x) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(x)[:10]) if x else None
    except ValueError:
        return None


def _instante(t: str) -> dt.datetime:
    return dt.datetime.fromisoformat(str(t).replace("Z", "+00:00"))


def filas_barras(fuente: str, dataset: str, manifiesto: dict, crudo: bytes) -> list[dict]:
    datos = json.loads(crudo.decode("utf-8"))
    filas: list[dict] = []
    if (fuente, dataset) == ("alpaca", "barras_1d"):
        for simbolo, barras in (datos.get("bars") or {}).items():
            for b in barras or []:
                filas.append({
                    "ticker": ticker_canonico(simbolo),
                    "fecha": fecha_et(_instante(b["t"])),
                    "apertura": _f(b.get("o")), "maximo": _f(b.get("h")), "minimo": _f(b.get("l")),
                    "cierre": _f(b.get("c")), "volumen": _i(b.get("v")),
                    "num_operaciones": _i(b.get("n")), "vwap": _f(b.get("vw")),
                })
    elif (fuente, dataset) == ("tiingo", "precios_diarios"):
        ticker = ticker_canonico(manifiesto["ticker"])
        for r in datos:
            filas.append({
                "ticker": ticker, "fecha": _fecha(r.get("date")),
                "apertura": _f(r.get("open")), "maximo": _f(r.get("high")), "minimo": _f(r.get("low")),
                "cierre": _f(r.get("close")), "volumen": _i(r.get("volume")),
                "num_operaciones": None, "vwap": None,
            })
    else:
        raise ValueError(f"no hay parseo de barras para {fuente}/{dataset}")
    return filas


def _agregar(filas: list[dict]) -> list[dict]:
    """Une acciones con la misma llave (ticker, fecha_ex, tipo) dentro de una observación: un dividendo regular y
    uno especial el mismo día se suman; dos splits el mismo día se multiplican."""
    unidas: dict[tuple, dict] = {}
    for f in filas:
        k = (f["ticker"], f["fecha_ex"], f["tipo"])
        if k not in unidas:
            unidas[k] = dict(f)
            continue
        u = unidas[k]
        u["dividendo"] = (u["dividendo"] or 0.0) + (f["dividendo"] or 0.0)
        u["factor_split"] = (u["factor_split"] or 1.0) * (f["factor_split"] or 1.0)
        u["detalle"] = json.dumps([json.loads(u["detalle"]), json.loads(f["detalle"])], ensure_ascii=False)
    return list(unidas.values())


def filas_acciones(fuente: str, dataset: str, manifiesto: dict, crudo: bytes) -> list[dict]:
    """Acciones corporativas: `factor_split` = acciones nuevas por cada vieja (1 = sin split), `dividendo` en efectivo
    por acción (0 = sin dividendo). Tipos de Alpaca no numéricos (fusiones, cambios de nombre, dividendos en
    acciones...) entran con valores neutros y el registro crudo en `detalle` (NO se usan en el ajuste todavía)."""
    datos = json.loads(crudo.decode("utf-8"))
    filas: list[dict] = []
    if (fuente, dataset) == ("alpaca", "acciones_corporativas"):
        for grupo, lista in (datos.get("corporate_actions") or {}).items():
            tipo = TIPOS_ALPACA.get(grupo, grupo)
            for a in lista or []:
                simbolo = a.get("symbol") or a.get("old_symbol") or a.get("acquiree_symbol")
                fecha_ex = _fecha(a.get("ex_date") or a.get("process_date") or a.get("effective_date"))
                if not simbolo or fecha_ex is None:
                    continue
                factor, dividendo = 1.0, 0.0
                if tipo in ("split", "split_inverso"):
                    nuevo, viejo = _f(a.get("new_rate")), _f(a.get("old_rate"))
                    if not nuevo or not viejo:
                        continue
                    factor = nuevo / viejo
                elif tipo == "dividendo":
                    dividendo = _f(a.get("rate")) or 0.0
                filas.append({
                    "ticker": ticker_canonico(simbolo), "fecha_ex": fecha_ex, "tipo": tipo,
                    "factor_split": factor, "dividendo": dividendo,
                    "fecha_registro": _fecha(a.get("record_date")), "fecha_pago": _fecha(a.get("payable_date")),
                    "id_fuente": str(a["id"]) if a.get("id") else None,
                    "detalle": json.dumps(a, ensure_ascii=False, sort_keys=True),
                })
    elif (fuente, dataset) == ("tiingo", "precios_diarios"):
        ticker = ticker_canonico(manifiesto["ticker"])
        for r in datos:
            fecha = _fecha(r.get("date"))
            if fecha is None:
                continue
            split, div = _f(r.get("splitFactor")), _f(r.get("divCash"))
            base = {"ticker": ticker, "fecha_ex": fecha, "fecha_registro": None, "fecha_pago": None, "id_fuente": None}
            if split is not None and split > 0 and abs(split - 1.0) > 1e-12:
                filas.append({**base, "tipo": "split" if split > 1 else "split_inverso", "factor_split": split,
                              "dividendo": 0.0, "detalle": json.dumps({"splitFactor": split})})
            if div:
                filas.append({**base, "tipo": "dividendo", "factor_split": 1.0, "dividendo": div,
                              "detalle": json.dumps({"divCash": div})})
    else:
        raise ValueError(f"no hay parseo de acciones para {fuente}/{dataset}")
    return _agregar(filas)
