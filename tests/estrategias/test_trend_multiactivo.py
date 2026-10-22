"""C1 (TSMOM con volatilidad objetivo): señales, escalamiento y corrida de punta a punta sobre datos sintéticos."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from eslabon.backtest import (
    ConfigBacktest,
    ModeloCostos,
    auditar_look_ahead,
    correr_backtest,
    correr_benchmark,
    generar_reporte,
    interruptor_burbuja,
)
from eslabon.datos import FuenteSintetica, Panel
from eslabon.estrategias import ConfigTrend, TrendMultiactivo
from eslabon.riesgo import Instrumento

U = ["SPY", "QQQ", "TLT", "IEF", "GLD", "DBC", "EEM", "VNQ", "SMH"]
MU = {"SPY": 0.07, "QQQ": 0.09, "TLT": 0.02, "IEF": 0.02, "GLD": 0.03, "DBC": 0.0, "EEM": 0.04, "VNQ": 0.05,
      "SMH": 0.12}
SIGMA = {"SPY": 0.16, "QQQ": 0.20, "TLT": 0.13, "IEF": 0.06, "GLD": 0.15, "DBC": 0.18, "EEM": 0.22, "VNQ": 0.20,
         "SMH": 0.30}


@lru_cache(maxsize=None)
def panel() -> Panel:
    f = FuenteSintetica(U, "2014-01-01", "2020-12-31", semilla=21, mu=MU, sigma=SIGMA, correlacion=0.25,
                        splits={("QQQ", "2016-06-01"): 2.0}, dividendos={("TLT", "2017-03-01"): 0.008},
                        inicio_cotizacion={"VNQ": "2015-06-01"})
    return Panel.desde_fuente(f, U, "2014-01-01", "2020-12-31")


def test_config_valida_lookbacks_y_apalancamiento():
    with pytest.raises(ValueError, match="3 a 12"):
        ConfigTrend(lookbacks_meses=(1, 6))
    with pytest.raises(ValueError, match="apalancamiento"):
        ConfigTrend(exposicion_max=1.5)
    c = ConfigTrend(lookbacks_meses=(12, 3, 3))
    assert c.lookbacks_meses == (3, 12) and c.historia_minima == 253
    assert c.como_dict()["estrategia"].startswith("C1")


def test_sin_historia_suficiente_queda_en_efectivo():
    p = panel()
    assert TrendMultiactivo()(p.vista(p.fechas[200])) == {}


def _panel_tendencias() -> Panel:
    """SUBE con tendencia clara, BAJA cayendo, PLANO con deriva nula."""
    f = FuenteSintetica(["SUBE", "BAJA", "PLANO"], "2015-01-01", "2016-12-30", semilla=1,
                        mu={"SUBE": 0.6, "BAJA": -0.6, "PLANO": 0.0}, sigma=0.10, correlacion=0.0)
    return Panel.desde_fuente(f, ["SUBE", "BAJA", "PLANO"], "2015-01-01", "2016-12-30")


def test_senal_larga_en_tendencia_y_cero_en_caida():
    p = _panel_tendencias()
    v = p.vista(p.fechas[-1])
    s = TrendMultiactivo().senales(v)
    assert s["SUBE"] == 1.0 and s["BAJA"] == 0.0
    w = TrendMultiactivo()(v)
    assert "SUBE" in w and "BAJA" not in w


@settings(max_examples=25, deadline=None)
@given(st.integers(300, 1700), st.sampled_from([0.05, 0.10, 0.15]),
       st.sampled_from([(3,), (6,), (12,), (3, 6, 12)]))
def test_pesos_largos_sin_apalancamiento_y_vol_objetivo(pos, vol_obj, lbs):
    p = panel()
    t = p.fechas[pos]
    cfg = ConfigTrend(lookbacks_meses=lbs, vol_objetivo=vol_obj)
    w = TrendMultiactivo(cfg)(p.vista(t))
    assert all(x > 0 for x in w.values())
    assert sum(w.values()) <= 1.0 + 1e-12
    if w:
        v = p.vista(t)
        rend = v.cierre[list(w)].iloc[-cfg.ventana_vol - 1:].pct_change().iloc[1:]
        x = np.array(list(w.values()))
        vol_p = math.sqrt(x @ (rend.cov().to_numpy() * 252) @ x)
        if sum(w.values()) < 1.0 - 1e-9:  # sin tope de exposición, la vol ex ante es exactamente la objetivo
            assert vol_p == pytest.approx(vol_obj, rel=1e-9)
        else:
            assert vol_p <= vol_obj + 1e-9


def test_c1_sin_look_ahead():
    cfg = ConfigTrend(lookbacks_meses=(3, 12))
    assert auditar_look_ahead(lambda pnl: TrendMultiactivo(cfg), panel(), n_fechas=8) == []


@pytest.mark.parametrize("broker,capital", [("alpaca", 1_100), ("ibkr_tiered", 1_100), ("ibkr_tiered", 540)])
def test_c1_de_punta_a_punta(broker, capital):
    p = panel()
    estrategia = TrendMultiactivo()
    catalogo = {s: Instrumento(s, tipo="etf", temas="cadena_ia" if s == "SMH" else (), admite_fraccion=True)
                for s in U}
    cfg = ConfigBacktest(capital=capital, costos=ModeloCostos.para(broker), rebalanceo="mensual",
                         catalogo=catalogo, interruptores=interruptor_burbuja("SMH", "SPY"),
                         desde=p.fechas[estrategia.config.historia_minima])
    r = correr_backtest(estrategia, p, cfg)
    b = correr_benchmark(p, cfg)
    rep = generar_reporte(r, b, n_intentos=1, nombre=f"C1 {broker} {capital}")
    m = rep.metricas
    assert len(r.equity) == len(p.fechas) - estrategia.config.historia_minima
    assert np.isfinite(r.equity).all() and (r.efectivo >= -1e-6).all()
    assert len(r.operaciones) > 0 and m["costo_total"] > 0
    for clave in ("cagr", "vol", "sharpe", "sortino", "max_drawdown", "rotacion_anual"):
        assert np.isfinite(m[clave]) or clave == "sortino"
    if broker == "ibkr_tiered":
        assert (r.operaciones["comision"] >= 0.35 - 1e-12).all()  # cada orden paga al menos el mínimo
        assert np.allclose(r.posiciones.to_numpy(), np.round(r.posiciones.to_numpy()))
    else:
        assert r.operaciones["comision"].sum() == 0
    assert "Benchmark buy & hold neto" in rep.texto()
    # el gestor nunca dejó un ETF por encima del 20 % en sus decisiones
    libres = r.decisiones[~r.decisiones["congelada"]]
    assert (libres["peso_final"] <= 0.20 + 1e-7).all()
