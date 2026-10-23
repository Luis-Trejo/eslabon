"""Métricas netas y reporte de un backtest (ARQUITECTURA.md §5): CAGR, vol, Sharpe, Sortino, drawdown, costos,
rotación, benchmark buy & hold neto y la vara de `linea_sharpe_minimo` con el N real del registro de intentos."""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any, Mapping

import numpy as np
import pandas as pd

from eslabon.datos import Panel
from eslabon.validacion import (
    RegistroIntentos,
    dsr_de_retornos,
    linea_sharpe_minimo,
    sharpe_anualizado,
    sharpe_por_periodo,
)

from .motor import ConfigBacktest, ResultadoBacktest, correr_backtest

PERIODOS = 252
ALARMA_SHARPE = 1.5  # ARQUITECTURA.md §5: arriba de esto se revisa por fuga antes de creerle


def estrategia_buy_and_hold(simbolo: str = "SPY"):
    def _bh(vista):
        return {simbolo: 1.0}
    return _bh


def correr_benchmark(panel: Panel, config: ConfigBacktest, simbolo: str = "SPY") -> ResultadoBacktest:
    """Buy & hold neto con el MISMO broker, capital y costos; sin gestor (es la vara, no una estrategia)."""
    if simbolo not in panel.simbolos:
        raise KeyError(f"el benchmark {simbolo} no está en el panel")
    cfg = replace(config, usar_gestor=False, rebalanceo="inicio", interruptores=None)
    return correr_backtest(estrategia_buy_and_hold(simbolo), panel, cfg)


def max_drawdown(equity: pd.Series) -> tuple[float, int]:
    """(drawdown máximo como fracción negativa, duración máxima bajo el agua en sesiones)."""
    pico = equity.cummax()
    dd = equity / pico - 1
    bajo = (dd < 0).to_numpy()
    dur = mejor = 0
    for b in bajo:
        dur = dur + 1 if b else 0
        mejor = max(mejor, dur)
    return float(dd.min()) if len(dd) else 0.0, mejor


def metricas(resultado: ResultadoBacktest) -> dict[str, float]:
    eq = resultado.equity
    r = resultado.retornos
    anios = (len(eq) - 1) / PERIODOS
    final = float(eq.iloc[-1])
    cagr = (final / resultado.capital_inicial) ** (1 / anios) - 1 if anios > 0 and final > 0 else float("nan")
    vol = float(r.std(ddof=1) * math.sqrt(PERIODOS)) if len(r) > 1 else float("nan")
    abajo = np.sqrt(np.mean(np.minimum(r.to_numpy(), 0.0) ** 2)) if len(r) else 0.0
    sortino = float(r.mean() / abajo * math.sqrt(PERIODOS)) if abajo > 0 else float("nan")
    sharpe = sharpe_anualizado(r) if len(r) > 1 else float("nan")
    dd, dur = max_drawdown(eq)
    costos = resultado.costos_pagados()
    return {
        "anios": anios, "capital_inicial": resultado.capital_inicial, "equity_final": final,
        "equity_final_con_salida_fx": resultado.equity_neta_salida_fx(), "cagr": cagr, "vol": vol,
        "sharpe": sharpe, "sharpe_por_periodo": sharpe_por_periodo(r) if len(r) > 1 else float("nan"),
        "sortino": sortino, "max_drawdown": dd, "duracion_drawdown": float(dur),
        "costo_total": float(costos["total"]), "costo_pct_capital": float(costos["total"] / resultado.capital_inicial),
        "costo_anual_pct_equity": float(costos["total"] / eq.mean() / anios) if anios > 0 else float("nan"),
        "rotacion_anual": resultado.rotacion_anual(), "n_operaciones": float(len(resultado.operaciones)),
        "paros_globales": float((resultado.eventos["tipo"] == "paro_global").sum()),
    }


@dataclass
class Reporte:
    nombre: str
    metricas: dict[str, float]
    costos: pd.Series
    benchmark: dict[str, float] | None
    correlacion_benchmark: float | None
    n_intentos: int
    dsr: float | None
    linea_sharpe: str
    advertencias: list[str] = field(default_factory=list)

    def texto(self) -> str:
        m = self.metricas
        lin = [f"Reporte de backtest: {self.nombre}",
               f"  Periodo: {m['anios']:.2f} años | capital inicial {m['capital_inicial']:,.2f} USD"
               f" -> final {m['equity_final']:,.2f} (con salida FX {m['equity_final_con_salida_fx']:,.2f})",
               f"  CAGR {m['cagr']:.2%} | vol {m['vol']:.2%} | Sharpe {m['sharpe']:.2f} | Sortino {m['sortino']:.2f}",
               f"  Max drawdown {m['max_drawdown']:.2%} ({m['duracion_drawdown']:.0f} sesiones bajo el agua)",
               f"  Costos pagados {m['costo_total']:,.2f} USD ({m['costo_pct_capital']:.2%} del capital; "
               f"{m['costo_anual_pct_equity']:.2%} anual) | rotación {m['rotacion_anual']:.2f}x/año"
               f" | {m['n_operaciones']:.0f} operaciones",
               "  Desglose: " + ", ".join(f"{k} {v:,.2f}" for k, v in self.costos.items() if k != "total")]
        if self.benchmark:
            b = self.benchmark
            lin.append(f"  Benchmark buy & hold neto: CAGR {b['cagr']:.2%} | Sharpe {b['sharpe']:.2f} | "
                       f"max DD {b['max_drawdown']:.2%} | costos {b['costo_total']:,.2f} USD")
            lin.append(f"  Diferencia de CAGR {m['cagr'] - b['cagr']:+.2%} | correlación diaria "
                       f"{self.correlacion_benchmark:.2f}" if self.correlacion_benchmark is not None
                       else f"  Diferencia de CAGR {m['cagr'] - b['cagr']:+.2%}")
        lin.append(f"  DSR con N = {self.n_intentos}: {self.dsr:.3f}" if self.dsr is not None
                   else f"  DSR con N = {self.n_intentos}: no calculable")
        lin.append("  " + self.linea_sharpe)
        lin += [f"  [advertencia] {a}" for a in self.advertencias]
        return "\n".join(lin)


def generar_reporte(
    resultado: ResultadoBacktest, benchmark: ResultadoBacktest | None = None,
    registro: RegistroIntentos | None = None, n_intentos: int | None = None, nombre: str = "",
    datos_con_deslistadas: bool = False,
) -> Reporte:
    """N de intentos: `n_intentos` si se da; si no, todas las configuraciones únicas del registro (D-019); mínimo 1."""
    m = metricas(resultado)
    sharpes = None
    if n_intentos is None:
        n_intentos = registro.contar() if registro is not None else 1
    if registro is not None:
        s = registro.sharpes()  # convención de validacion: "sharpe" = por periodo
        sharpes = s if s.size > 1 else None
    n_intentos = max(int(n_intentos), 1)
    r = resultado.retornos
    try:
        dsr = dsr_de_retornos(r, n_intentos, sharpes_intentos=sharpes) if len(r) > 2 else None
    except ValueError:
        dsr = None
    adv = []
    if not datos_con_deslistadas:
        adv.append("optimista - con sesgo de supervivencia (universo sin deslistadas); no cuenta para pasar de fase")
    if math.isfinite(m["sharpe"]) and m["sharpe"] > ALARMA_SHARPE:
        adv.append(f"Sharpe {m['sharpe']:.2f} > {ALARMA_SHARPE}: revisar fuga de datos antes de creerle")
    if m["paros_globales"]:
        adv.append(f"el gestor detuvo la operación {m['paros_globales']:.0f} veces (ver eventos 'paro_global')")
    if m["n_operaciones"] == 0:
        adv.append("la estrategia no operó (¿capital insuficiente para acciones enteras o warm-up sin datos?)")
    bm = corr = None
    if benchmark is not None:
        bm = metricas(benchmark)
        if bm["n_operaciones"] == 0:
            adv.append("el benchmark no pudo comprar ni una unidad (acciones enteras vs capital): queda en efectivo")
        rb = benchmark.retornos.reindex(r.index)
        if len(r) > 2 and r.std() > 0 and rb.std() > 0:
            corr = float(r.corr(rb))
    return Reporte(nombre=nombre, metricas=m, costos=resultado.costos_pagados(), benchmark=bm,
                   correlacion_benchmark=corr, n_intentos=n_intentos, dsr=dsr,
                   linea_sharpe=linea_sharpe_minimo(n_intentos, max(m["anios"], 1e-6)), advertencias=adv)


def registrar_corrida(
    registro: RegistroIntentos, familia: str, configuracion: Mapping[str, Any], reporte: Reporte,
    hipotesis: str | None = None, notas: str = "", *, datos: Mapping[str, Any] | None = None,
    semilla: int | None = None, commit: str | None = None,
) -> dict[str, Any]:
    """Toda corrida suma al N (incluidas las que fallan). Convención de `eslabon.validacion`: `sharpe` va por
    periodo (para la varianza del DSR) y `sharpe_anual` anualizado. `datos` = snapshot/rango de datos usados."""
    m = reporte.metricas
    return registro.registrar(familia, configuracion, {
        "sharpe": m["sharpe_por_periodo"], "sharpe_anual": m["sharpe"], "cagr": m["cagr"],
        "max_drawdown": m["max_drawdown"], "costo_total": m["costo_total"], "anios": m["anios"],
    }, hipotesis=hipotesis, notas=notas, datos=datos, semilla=semilla, commit=commit)
