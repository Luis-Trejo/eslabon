"""Estudio exploratorio: ¿cuánto se mueve cada instrumento por horizonte vs. cuánto cuesta operarlo?

Fase 0, solo exploración (Yahoo vía yfinance: fuente NO oficial, nunca para producción).
No predice nada: mide el "margen bruto" disponible por horizonte y cuánto acierto haría falta
para que los costos no se coman la operación.

Uso:  .venv\\Scripts\\python.exe research\\horizontes\\medir.py
Salida: data\\estudio-horizontes\\*.parquet (fuera de git) y resultados.md junto a este script.
"""

from __future__ import annotations

import datetime as dt
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / "data" / "estudio-horizontes"
SALIDA = Path(__file__).with_name("resultados.md")

TICKERS = [
    "SPY", "QQQ", "IWM", "DIA", "TLT", "GLD", "XLK", "XLF", "XLE",
    "EEM", "EWY", "FXI", "MCHI", "KWEB", "AAPL", "NVDA",
]

# Horizontes: (etiqueta, minutos de sesión regular o días hábiles, fuente)
HORIZONTES_INTRA = [("1 min", 1), ("5 min", 5), ("15 min", 15), ("1 hora", 60)]
HORIZONTES_DIA = [("1 día", 1), ("1 semana", 5), ("1 mes", 21)]
SESION_MIN = 390  # 09:30-16:00 ET

# Escenarios de capital y broker. Comisiones: investigacion/01 (IBKR Tiered mín. 0.35 USD/orden;
# Alpaca 0). Tarifa SEC sobre ventas: parámetro (se confirma la tasa 2026 en investigacion/09).
SEC_FEE = 20.60 / 1_000_000  # Section 31, vigente desde el 4-abr-2026 (investigacion/09); TAF = 0 en 2026
# Spread mediano de 30 días publicado por el emisor, expresado en ticks de 0.01 USD (investigacion/09 §3.1,
# datos al 20-oct-2026). QQQ, AAPL y NVDA: 1 tick [NO VERIFICADO]. Se convierte a fracción con el último precio.
SPREAD_TICKS = {"EWY": 2.5}  # el resto: 1 tick
ESCENARIOS = {
    "Alpaca, 1,000 USD": dict(comision=0.0, posicion=1000.0),
    "IBKR Tiered, 1,000 USD": dict(comision=0.35, posicion=1000.0),
    "IBKR Tiered, 270 USD": dict(comision=0.35, posicion=270.0),
}


def bajar(ticker: str) -> dict[str, pd.DataFrame]:
    """Barras de 1 min (últimos ~28 días, en tramos de 7) y diarias (10 años). Cachea en Parquet."""
    DATOS.mkdir(parents=True, exist_ok=True)
    salida = {}
    for nombre in ("1m", "1d"):
        cache = DATOS / f"{ticker}_{nombre}.parquet"
        if cache.exists():
            salida[nombre] = pd.read_parquet(cache)
            continue
        if nombre == "1m":
            hoy = dt.date.today()
            partes = []
            for k in range(4):
                fin = hoy - dt.timedelta(days=7 * k)
                ini = fin - dt.timedelta(days=7)
                d = yf.download(ticker, start=ini, end=fin + dt.timedelta(days=1), interval="1m",
                                auto_adjust=False, progress=False, prepost=False)
                if len(d):
                    partes.append(d)
            df = pd.concat(partes) if partes else pd.DataFrame()
        else:
            df = yf.download(ticker, period="10y", interval="1d", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[~df.index.duplicated()].sort_index()
        df.to_parquet(cache)
        salida[nombre] = df
    return salida


def spread_abdi_ranaldo(df: pd.DataFrame) -> float:
    """Spread efectivo estimado (fracción) con Abdi & Ranaldo (2017, RFS) sobre barras de 1 min.

    s^2 = 4 * E[(c_t - eta_t) * (c_t - eta_{t+1})], eta = (log H + log L) / 2. Se calcula por día
    (sin cruzar la noche) y se toma la mediana de los días con estimación positiva.
    """
    lc, lh, ll = np.log(df["Close"]), np.log(df["High"]), np.log(df["Low"])
    eta = (lh + ll) / 2
    tmp = pd.DataFrame({"c": lc, "eta": eta, "eta1": eta.shift(-1), "dia": df.index.date})
    tmp = tmp[tmp["dia"] == pd.Series(tmp["dia"]).shift(-1).values]
    prod = (tmp["c"] - tmp["eta"]) * (tmp["c"] - tmp["eta1"])
    por_dia = (4 * prod.groupby(tmp["dia"]).mean()).clip(lower=0) ** 0.5
    por_dia = por_dia[por_dia > 0]
    return float(por_dia.median()) if len(por_dia) else float("nan")


def movimientos_intradia(df: pd.DataFrame, minutos: int) -> pd.Series:
    """|retorno log| en ventanas no traslapadas de `minutos` dentro de la misma sesión."""
    c = df["Close"]
    dias = pd.Series(df.index.date, index=df.index)
    rets = []
    for _, grupo in c.groupby(dias):
        g = grupo.iloc[::minutos]
        if len(g) > 1:
            rets.append(np.log(g).diff().dropna())
    return pd.concat(rets).abs() if rets else pd.Series(dtype=float)


def movimientos_diarios(df: pd.DataFrame, dias: int) -> pd.Series:
    c = df["Close"].iloc[::dias]
    return np.log(c).diff().dropna().abs()


def costo_redondo(spread: float, comision: float, posicion: float) -> float:
    """Costo de ida y vuelta como fracción: spread completo + 2 comisiones + tarifa SEC en la venta."""
    return spread + 2 * comision / posicion + SEC_FEE


def main() -> int:
    filas = []
    for t in TICKERS:
        try:
            d = bajar(t)
        except Exception as e:  # noqa: BLE001 — exploración: se reporta y se sigue
            print(f"{t}: error al bajar ({e})", file=sys.stderr)
            continue
        m1, d1 = d["1m"], d["1d"]
        if m1.empty or d1.empty:
            print(f"{t}: sin datos", file=sys.stderr)
            continue
        spread_ar = spread_abdi_ranaldo(m1)
        spread = SPREAD_TICKS.get(t, 1.0) * 0.01 / float(m1["Close"].iloc[-1])
        comunes = dict(ticker=t, spread=spread, spread_ar=spread_ar)
        for etiqueta, n in HORIZONTES_INTRA:
            mov = movimientos_intradia(m1, n)
            filas.append(dict(comunes, horizonte=etiqueta, n_obs=len(mov), mediana_abs=mov.median(),
                              media_abs=mov.mean(), ops_por_anio=252 * SESION_MIN / n))
        for etiqueta, n in HORIZONTES_DIA:
            mov = movimientos_diarios(d1, n)
            filas.append(dict(comunes, horizonte=etiqueta, n_obs=len(mov), mediana_abs=mov.median(),
                              media_abs=mov.mean(), ops_por_anio=252 / n))
        print(f"{t}: ok (1m: {len(m1)} barras, {m1.index.min():%Y-%m-%d} a {m1.index.max():%Y-%m-%d}; "
              f"1d: {len(d1)} barras; spread emisor {spread * 1e4:.2f} pb, Abdi-Ranaldo {spread_ar * 1e4:.2f} pb)")

    res = pd.DataFrame(filas)
    res.to_parquet(DATOS / "resultados.parquet")

    # Tabla por escenario: costo / movimiento típico y acierto mínimo para no perder.
    # Con ganancias y pérdidas del mismo tamaño (= media |r|), el acierto de equilibrio es
    # p* = 1/2 + c / (2 * E|r|). Por encima de 100 % = imposible.
    lineas = [
        "# Resultados: margen por horizonte (generado por `medir.py`)",
        "",
        f"Generado: {dt.datetime.now():%Y-%m-%d %H:%M} · Fuente: Yahoo vía yfinance (NO oficial; exploración).",
        "Ventana 1 min: últimos ~28 días de sesión regular. Diario: 10 años ajustados.",
        "Spread: mediana de 30 días publicada por el emisor (1 tick; EWY 2.5 ticks). Tarifa SEC "
        f"{SEC_FEE * 1e6:.2f} USD por millón vendido; FINRA TAF 0 en 2026. Sin deslizamiento extra: "
        "es el mejor caso para órdenes chicas en ETFs líquidos.",
        "",
        "**Cómo leer:** `acierto mínimo` = porcentaje de operaciones que tendrías que atinar (dirección) solo "
        "para no perder, si cada ganancia y cada pérdida mide lo que se mueve en promedio el instrumento en ese "
        "horizonte. Es un piso de costos, no una predicción de que se pueda lograr.",
        "",
    ]
    orden = [h for h, _ in HORIZONTES_INTRA + HORIZONTES_DIA]
    for nombre, esc in ESCENARIOS.items():
        lineas += [f"## Escenario: {nombre}", "",
                   "Acierto mínimo para empatar (con ganancias y pérdidas del tamaño del movimiento medio). "
                   "`—` = imposible (el costo supera el movimiento medio).", ""]
        tabla = {}
        for _, r in res.iterrows():
            c = costo_redondo(r["spread"], esc["comision"], esc["posicion"])
            p = 0.5 + c / (2 * r["media_abs"]) if r["media_abs"] > 0 else math.inf
            tabla.setdefault(r["ticker"], {})[r["horizonte"]] = "—" if p >= 1 else f"{p * 100:.1f} %"
        lineas.append("| Ticker | " + " | ".join(orden) + " |")
        lineas.append("|---|" + "---|" * len(orden))
        for t, v in tabla.items():
            lineas.append(f"| {t} | " + " | ".join(v.get(h, "") for h in orden) + " |")
        lineas.append("")

    lineas += ["## Movimiento medio |retorno| por horizonte (pb = 0.01 %)", ""]
    lineas.append("| Ticker | spread emisor | spread Abdi-Ranaldo | " + " | ".join(orden) + " |")
    lineas.append("|---|---|---|" + "---|" * len(orden))
    for t, g in res.groupby("ticker", sort=False):
        v = dict(zip(g["horizonte"], g["media_abs"]))
        lineas.append(f"| {t} | {g['spread'].iloc[0] * 1e4:.2f} | {g['spread_ar'].iloc[0] * 1e4:.2f} | "
                      + " | ".join(f"{v[h] * 1e4:.1f}" for h in orden) + " |")
    lineas += ["", "Abdi-Ranaldo (2017) estimado sobre barras de 1 min sale 2-4× arriba del spread publicado: "
               "sirve como escenario pesimista (incluye algo de ruido de microestructura).", ""]

    # Costo anual si se rota todo el capital en cada intervalo (techo de costos de operar "sin parar").
    lineas += ["## Costo anual de rotar todo el capital en cada intervalo (SPY, QQQ, EWY)", "",
               "| Ticker | Escenario | " + " | ".join(orden) + " |", "|---|---|" + "---|" * len(orden)]
    for t in ("SPY", "QQQ", "EWY"):
        g = res[res["ticker"] == t]
        for nombre, esc in ESCENARIOS.items():
            celdas = {r["horizonte"]: costo_redondo(r["spread"], esc["comision"], esc["posicion"])
                      * r["ops_por_anio"] for _, r in g.iterrows()}
            lineas.append(f"| {t} | {nombre} | " + " | ".join(f"{celdas[h] * 100:,.0f} %" for h in orden) + " |")
    lineas.append("")
    SALIDA.write_text("\n".join(lineas), encoding="utf-8")
    print(f"Escrito {SALIDA}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
