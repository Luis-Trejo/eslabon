"""Anti look-ahead: la estrategia solo ve datos <= t, ejecuta en t+1, y la auditoría atrapa a quien mira el futuro."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd
import pytest

from eslabon.backtest import ConfigBacktest, ModeloCostos, auditar_look_ahead, correr_backtest
from eslabon.datos import FuenteSintetica, Panel
from eslabon.estrategias import ConfigTrend, TrendMultiactivo
from eslabon.riesgo import ParametrosRiesgo

U = ["SPY", "TLT", "GLD", "EEM"]
PARAMS = ParametrosRiesgo(tope_posicion_etf=0.5, tope_correlacion_portafolio=None, exigir_matriz_correlacion=False)


@lru_cache(maxsize=None)
def panel() -> Panel:
    f = FuenteSintetica(U, "2018-01-01", "2019-06-28", semilla=11, splits={("GLD", "2018-08-01"): 2.0},
                        dividendos={("TLT", "2018-10-01"): 0.01})
    return Panel.desde_fuente(f, U, "2018-01-01", "2019-06-28")


def momentum_20(vista):
    r = vista.cierre.iloc[-1] / vista.cierre.iloc[-21] - 1 if len(vista.cierre) > 21 else None
    if r is None:
        return {}
    ganadores = r[r > 0].index
    return {s: 0.9 / len(ganadores) for s in ganadores} if len(ganadores) else {}


def cfg(**kw) -> ConfigBacktest:
    base = dict(capital=10_000, costos=ModeloCostos.para("alpaca"), rebalanceo="diario", parametros_riesgo=PARAMS,
                topes_perdida=False)
    base.update(kw)
    return ConfigBacktest(**base)


def test_la_estrategia_nunca_ve_fechas_posteriores():
    vistas = []

    def espia(vista):
        vistas.append((vista.fecha, vista.cierre.index.max(), vista.apertura.index.max(), vista.volumen.index.max()))
        # intentar mirar el futuro desde la vista solo da NaN
        assert vista.cierre.shift(-1).iloc[-1].isna().all()
        return {}

    correr_backtest(espia, panel(), cfg())
    assert len(vistas) == len(panel().fechas) - 1  # la última decisión no se ejecuta, no se pide
    assert all(t == a == b == c for t, a, b, c in vistas)


def test_perturbar_el_futuro_no_cambia_el_pasado():
    p = panel()
    corte = p.fechas[200]
    rng = np.random.default_rng(5)
    futuro = p.fechas > corte
    alterado = {}
    for campo in ("apertura", "maximo", "minimo", "cierre"):
        m = getattr(p, campo).copy()
        alterado[campo] = m
    choque = pd.DataFrame(np.exp(rng.normal(0, 0.05, p.cierre.shape)), index=p.fechas, columns=p.simbolos)
    choque[~futuro] = 1.0
    choque = choque.cumprod()
    for campo in alterado:
        alterado[campo] = alterado[campo] * choque
    q = Panel(**alterado, volumen=p.volumen, split=p.split, dividendo=p.dividendo)

    a = correr_backtest(momentum_20, p, cfg())
    b = correr_backtest(momentum_20, q, cfg())
    pd.testing.assert_series_equal(a.equity.loc[:corte], b.equity.loc[:corte])
    ops_a = a.operaciones[a.operaciones["fecha"] <= corte].reset_index(drop=True)
    ops_b = b.operaciones[b.operaciones["fecha"] <= corte].reset_index(drop=True)
    pd.testing.assert_frame_equal(ops_a, ops_b)
    dec_a = a.decisiones[a.decisiones["fecha"] <= corte].reset_index(drop=True)
    pd.testing.assert_frame_equal(dec_a, b.decisiones[b.decisiones["fecha"] <= corte].reset_index(drop=True))
    assert not a.equity.loc[corte:].iloc[2:].equals(b.equity.loc[corte:].iloc[2:])  # el futuro sí cambió


def test_ejecucion_en_apertura_del_dia_siguiente():
    p = panel()
    r = correr_backtest(momentum_20, p, cfg())
    assert len(r.operaciones) > 10
    for _, op in r.operaciones.iterrows():
        siguiente = p.fechas[p.fechas.get_loc(op["fecha_decision"]) + 1]
        assert op["fecha"] == siguiente
        assert op["precio"] == p.apertura.loc[siguiente, op["simbolo"]]


def test_auditoria_atrapa_estrategia_que_precalcula_con_el_futuro():
    def fabrica_tramposa(pnl: Panel):
        manana = pnl.cierre.pct_change(fill_method=None).shift(-1)  # rendimiento de MAÑANA: fuga clásica

        def estrategia(vista):
            fila = manana.loc[vista.fecha]
            buenos = fila[fila > 0].index
            return {s: 0.9 / len(buenos) for s in buenos} if len(buenos) else {}

        return estrategia

    problemas = auditar_look_ahead(fabrica_tramposa, panel(), n_fechas=10)
    assert problemas, "la auditoría debió detectar look-ahead"

    # y la trampa "funciona" en el motor (por eso hace falta la auditoría): gana muchísimo
    r = correr_backtest(fabrica_tramposa(panel()), panel(), cfg(costos=ModeloCostos.para("alpaca").sin_costos()))
    assert r.equity.iloc[-1] > 1.5 * r.capital_inicial


def test_auditoria_no_marca_estrategias_honestas():
    assert auditar_look_ahead(lambda pnl: momentum_20, panel(), n_fechas=10) == []
    c1 = ConfigTrend(lookbacks_meses=(3, 6), ventana_vol=40)
    assert auditar_look_ahead(lambda pnl: TrendMultiactivo(c1), panel(), n_fechas=8) == []
