"""Motor: buy & hold exacto, acciones corporativas, integración con el gestor y reporte."""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import numpy as np
import pandas as pd
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from eslabon.backtest import (
    ConfigBacktest,
    ModeloCostos,
    correr_backtest,
    correr_benchmark,
    estrategia_buy_and_hold,
    fechas_rebalanceo,
    generar_reporte,
    registrar_corrida,
)
from eslabon.datos import FuenteSintetica, Panel
from eslabon.riesgo import Instrumento, ParametrosRiesgo
from eslabon.validacion import RegistroIntentos, linea_sharpe_minimo

SIN_CORR = ParametrosRiesgo(tope_posicion_etf=1.0, tope_correlacion_portafolio=None, exigir_matriz_correlacion=False)


def panel_simple(splits=None, dividendos=None, precio=100.0) -> Panel:
    f = FuenteSintetica(["SPY"], "2019-01-01", "2019-12-31", semilla=2, precio_inicial=precio,
                        splits=splits, dividendos=dividendos)
    return Panel.desde_fuente(f, ["SPY"], "2019-01-01", "2019-12-31")


def test_fechas_de_rebalanceo():
    f = pd.bdate_range("2020-01-01", "2020-03-31")
    mens = sorted(fechas_rebalanceo(f, "mensual"))
    assert [d.date().isoformat() for d in mens] == ["2020-01-31", "2020-02-28", "2020-03-31"]
    assert fechas_rebalanceo(f, "inicio") == {f[0]}
    assert len(fechas_rebalanceo(f, "semanal")) == 14
    with pytest.raises(ValueError):
        fechas_rebalanceo(f, "anual")


def test_buy_and_hold_reproduce_el_retorno_de_la_serie():
    p = panel_simple()
    cfg = ConfigBacktest(capital=1_000, costos=ModeloCostos.para("alpaca").sin_costos())
    r = correr_benchmark(p, cfg)
    q = r.posiciones["SPY"].iloc[1]
    esperado = p.cierre["SPY"].iloc[-1] / p.apertura["SPY"].iloc[1]
    assert r.equity.iloc[-1] / 1_000 == pytest.approx(esperado, abs=1e-5)  # 6 decimales de fracción
    assert (r.equity.iloc[1:] / 1_000).to_numpy() == pytest.approx(
        (p.cierre["SPY"].iloc[1:] / p.apertura["SPY"].iloc[1]).to_numpy(), abs=1e-5)
    assert len(r.operaciones) == 1 and q > 0


def test_buy_and_hold_con_split_y_dividendo_cuadra_a_mano():
    p = panel_simple(splits={("SPY", "2019-05-01"): 2.0}, dividendos={("SPY", "2019-08-01"): 0.01})
    cfg = ConfigBacktest(capital=1_000, costos=ModeloCostos.para("alpaca").sin_costos())
    r = correr_benchmark(p, cfg)
    q0 = r.posiciones["SPY"].iloc[1]
    assert r.posiciones["SPY"].iloc[-1] == pytest.approx(2 * q0)
    d = p.dividendo.loc["2019-08-01", "SPY"]
    efectivo_esperado = r.efectivo.iloc[1] + 2 * q0 * d
    assert r.efectivo.iloc[-1] == pytest.approx(efectivo_esperado)
    assert r.equity.iloc[-1] == pytest.approx(efectivo_esperado + 2 * q0 * p.cierre["SPY"].iloc[-1])
    assert {"split", "dividendo"} <= set(r.eventos["tipo"])


def test_retencion_de_dividendos_eeuu_10pct():
    p = panel_simple(dividendos={("SPY", "2019-08-01"): 0.01})
    sin = ModeloCostos.para("alpaca").sin_costos()
    con = replace(sin, mercados=ModeloCostos().mercados)  # retención real; comisión/spread en 0
    a = correr_benchmark(p, ConfigBacktest(capital=1_000, costos=sin))
    b = correr_benchmark(p, ConfigBacktest(capital=1_000, costos=con))
    q = a.posiciones["SPY"].iloc[-1]
    d = p.dividendo.loc["2019-08-01", "SPY"]
    assert a.efectivo.iloc[-1] - b.efectivo.iloc[-1] == pytest.approx(0.10 * q * d, abs=1e-9)  # no hay ventas


def test_capital_chico_con_acciones_enteras_no_compra_spy_caro():
    p = panel_simple(precio=700.0)
    cfg = ConfigBacktest(capital=270, costos=ModeloCostos.para("ibkr_tiered"), parametros_riesgo=SIN_CORR)
    r = correr_benchmark(p, cfg)
    assert len(r.operaciones) == 0
    rep = generar_reporte(correr_backtest(lambda v: {"SPY": 1.0}, p, cfg), r)
    assert any("benchmark no pudo comprar" in a for a in rep.advertencias)
    # con fracciones (Alpaca) sí compra
    assert len(correr_benchmark(p, ConfigBacktest(capital=270, costos=ModeloCostos.para("alpaca"))).operaciones) == 1


def test_sin_gestor_rechaza_apalancamiento():
    p = panel_simple()
    cfg = ConfigBacktest(capital=1_000, usar_gestor=False, rebalanceo="inicio")
    with pytest.raises(ValueError, match="sin gestor"):
        correr_backtest(lambda v: {"SPY": 1.5}, p, cfg)


def test_simbolo_fuera_del_panel_es_error():
    with pytest.raises(ValueError, match="fuera del panel"):
        correr_backtest(lambda v: {"NADA": 0.1}, panel_simple(), ConfigBacktest(parametros_riesgo=SIN_CORR))


# ------------------------------------------------------------------ integración con el gestor

IA = "cadena_ia"
UNIV = ["SPY", "TLT", "GLD", "SMH", "NVDA", "AMD", "VRT", "TSM"]
CATALOGO = {
    "SPY": Instrumento("SPY", tipo="etf", admite_fraccion=True),
    "TLT": Instrumento("TLT", tipo="etf", admite_fraccion=True),
    "GLD": Instrumento("GLD", tipo="etf", admite_fraccion=True),
    "SMH": Instrumento("SMH", tipo="etf", temas=IA, admite_fraccion=True),
    "NVDA": Instrumento("NVDA", tipo="accion", capa="L02", temas=IA, admite_fraccion=True),
    "AMD": Instrumento("AMD", tipo="accion", capa="L02", temas=IA, admite_fraccion=True),
    "VRT": Instrumento("VRT", tipo="accion", capa="L09", temas=IA, admite_fraccion=True),
    "TSM": Instrumento("TSM", tipo="accion", capa="L04", temas=IA, admite_fraccion=True),
}
PARAMS = ParametrosRiesgo(tope_capa=0.08, max_ordenes_dia=5)


@lru_cache(maxsize=None)
def panel_gestor() -> Panel:
    f = FuenteSintetica(UNIV, "2021-01-01", "2021-06-30", semilla=4, correlacion=0.5,
                        precio_inicial={"SPY": 450, "TLT": 140, "GLD": 170, "SMH": 250, "NVDA": 130, "AMD": 90,
                                        "VRT": 30, "TSM": 110})
    return Panel.desde_fuente(f, UNIV, "2021-01-01", "2021-06-30")


def _verifica_topes(dec: pd.DataFrame, p: ParametrosRiesgo, burbuja: bool) -> None:
    tol = 1e-7
    topes_tema = p.topes_tema_vigentes(burbuja)
    for fecha, g in dec.groupby("fecha"):
        libres = g[~g["congelada"]]
        assert (g["cantidad_final"] >= 0).all()
        for _, d in libres.iterrows():
            inst = CATALOGO[d["simbolo"]]
            tope = p.tope_posicion_etf if inst.tipo == "etf" else p.tope_posicion_accion
            assert d["peso_final"] <= tope + tol, (fecha, d["simbolo"])
        if g["congelada"].any():
            continue  # posiciones congeladas pueden explicar un grupo excedido (el gestor lo alerta)
        assert g["peso_final"].sum() <= p.exposicion_bruta_max + tol
        for capa in {"L02", "L04", "L09"}:
            sims = [s for s, i in CATALOGO.items() if i.capa == capa]
            assert g[g["simbolo"].isin(sims)]["peso_final"].sum() <= p.tope_capa + tol
        for tema, tope in topes_tema.items():
            sims = [s for s, i in CATALOGO.items() if tema in i.temas]
            assert g[g["simbolo"].isin(sims)]["peso_final"].sum() <= tope + tol
        aumentos = (g["cantidad_final"] > g["cantidad_actual"]).sum()
        assert aumentos <= p.max_ordenes_dia


@settings(max_examples=12, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(st.integers(0, 10_000), st.booleans(), st.sampled_from(["alpaca", "ibkr_tiered"]))
def test_nada_viola_topes_del_gestor(semilla, burbuja, broker):
    from eslabon.riesgo import EstadoInterruptores

    p = panel_gestor()

    def aleatoria(vista):
        rng = np.random.default_rng(semilla + vista.fecha.toordinal())
        w = rng.uniform(-0.1, 0.6, len(UNIV)) * (rng.random(len(UNIV)) < 0.8)
        return dict(zip(UNIV, w))

    cfg = ConfigBacktest(capital=5_000, costos=ModeloCostos.para(broker), rebalanceo="semanal", catalogo=CATALOGO,
                         parametros_riesgo=PARAMS, interruptores=EstadoInterruptores(burbuja_activa=burbuja),
                         ventana_covarianza=20)
    r = correr_backtest(aleatoria, p, cfg)
    assert (r.posiciones >= -1e-12).all().all()
    assert (r.efectivo >= -1e-6).all()
    dec = r.decisiones
    assert len(dec) > 0
    _verifica_topes(dec, PARAMS, burbuja)
    if broker == "ibkr_tiered":  # acciones enteras
        assert np.allclose(r.posiciones.to_numpy(), np.round(r.posiciones.to_numpy()))
    # lo ejecutado nunca excede lo aprobado (ventas iguales; compras <= por efectivo)
    aprob = dec.assign(orden=dec["cantidad_final"] - dec["cantidad_actual"]).set_index(["fecha", "simbolo"])["orden"]
    for _, op in r.operaciones.iterrows():
        o = aprob[(op["fecha_decision"], op["simbolo"])]
        if o < 0:
            assert op["cantidad"] == pytest.approx(o)
        else:
            assert 0 < op["cantidad"] <= o + 1e-9


def test_gestor_sin_matriz_rechaza_aumentos_en_warm_up():
    p = panel_gestor()
    cfg = ConfigBacktest(capital=5_000, costos=ModeloCostos.para("alpaca"), rebalanceo="diario", catalogo=CATALOGO,
                         ventana_covarianza=60)
    r = correr_backtest(lambda v: {"SPY": 0.1}, p, cfg)
    primera = r.operaciones["fecha_decision"].min()
    assert primera >= p.fechas[59]  # sin 60 sesiones de covarianza no hay aumentos


# ------------------------------------------------------------------ reporte

def test_reporte_con_registro_de_intentos(tmp_path):
    p = panel_gestor()
    reg = RegistroIntentos(tmp_path / "intentos.jsonl")
    for v in (1, 2, 3):
        reg.registrar("prueba", {"v": v}, {"sharpe": 0.01 * v})
    cfg = ConfigBacktest(capital=1_100, costos=ModeloCostos.para("alpaca"), catalogo=CATALOGO,
                         parametros_riesgo=SIN_CORR, rebalanceo="mensual")
    r = correr_backtest(lambda v: {"SPY": 0.2, "TLT": 0.2}, p, cfg)
    b = correr_benchmark(p, cfg)
    rep = generar_reporte(r, b, registro=reg, nombre="prueba")
    assert rep.n_intentos == 3
    assert rep.linea_sharpe == linea_sharpe_minimo(3, rep.metricas["anios"])
    txt = rep.texto()
    for clave in ("CAGR", "Sharpe", "Sortino", "Max drawdown", "Costos pagados", "Benchmark", "N = 3",
                  "sesgo de supervivencia"):
        assert clave in txt
    assert rep.metricas["costo_total"] == pytest.approx(r.costos_pagados()["total"])
    assert rep.metricas["costo_total"] > 0 and rep.correlacion_benchmark is not None
    registrar_corrida(reg, "prueba", {"v": 4}, rep)
    assert reg.contar() == 4 and reg.sharpes().size == 4
    assert generar_reporte(r, n_intentos=50).n_intentos == 50
