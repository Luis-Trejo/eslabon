"""Costos calculados a mano por broker y mercado, más propiedades con hypothesis."""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from eslabon.backtest import (
    ALPACA,
    IBKR_FIXED,
    IBKR_TIERED,
    ConfigBacktest,
    ModeloCostos,
    correr_backtest,
)
from eslabon.datos import FuenteSintetica, Panel
from eslabon.riesgo import ParametrosRiesgo

# Sin spread ni deslizamiento para aislar comisiones y tarifas.
LIMPIO = dict(spreads_bps={}, spread_default_bps=0.0, deslizamiento_bps=0.0, coef_deslizamiento_vol=0.0)


def test_ibkr_tiered_una_accion_spy_paga_el_minimo():
    c = ModeloCostos.para("ibkr_tiered", **LIMPIO).costo_orden("SPY", 1, 680.0)
    assert c.comision == pytest.approx(0.35)  # 0.0035 < 0.35 mínimo; 1 % = 6.80 no topa
    assert c.sec == 0 and c.total == pytest.approx(0.35)


def test_ibkr_tiered_por_accion_y_tope_1pct():
    m = ModeloCostos.para("ibkr_tiered", **LIMPIO)
    assert m.costo_orden("XYZ", 200, 50.0).comision == pytest.approx(0.70)  # 200 * 0.0035
    assert m.costo_orden("XYZ", 1, 10.0).comision == pytest.approx(0.10)  # tope 1 % de 10 USD < mínimo
    assert ModeloCostos.para("ibkr_fixed", **LIMPIO).costo_orden("SPY", 1, 680.0).comision == pytest.approx(1.0)


def test_alpaca_sin_comision_y_sec_en_venta():
    m = ModeloCostos.para("alpaca", **LIMPIO)
    compra = m.costo_orden("SPY", 10, 500.0)
    assert compra.total == 0.0
    venta = m.costo_orden("SPY", -10, 500.0)  # 5,000 * 20.60 / 1e6 = 0.103 -> 0.11 al centavo hacia arriba
    assert venta.comision == 0 and venta.sec == pytest.approx(0.11) and venta.total == pytest.approx(0.11)
    sin_redondeo = ModeloCostos.para("alpaca", redondear_sec_al_centavo=False, **LIMPIO)
    assert sin_redondeo.costo_orden("SPY", -10, 500.0).sec == pytest.approx(0.103)


def test_impuestos_corea_y_hong_kong():
    m = ModeloCostos.para("ibkr_tiered", mercado_por_simbolo={"005930": "KR", "0700": "HK"}, **LIMPIO)
    kr_v = m.costo_orden("005930", -10, 100.0)
    assert kr_v.impuesto == pytest.approx(2.0)  # 0.20 % de 1,000
    assert m.costo_orden("005930", 10, 100.0).impuesto == 0.0
    assert kr_v.comision == pytest.approx(4_000 / 1_400)  # 0.06 % = 0.60 < mínimo KRW 4,000
    assert m.costo_orden("0700", 10, 100.0).impuesto == pytest.approx(1.0)  # 0.1 % por lado
    assert m.costo_orden("0700", -10, 100.0).impuesto == pytest.approx(1.0)
    assert kr_v.sec == 0  # la SEC solo aplica en EE.UU.


def test_alpaca_no_opera_corea():
    m = ModeloCostos.para("alpaca", mercado_por_simbolo={"005930": "KR"})
    with pytest.raises(KeyError, match="no opera"):
        m.costo_orden("005930", 1, 100.0)


def test_spread_deslizamiento_y_fx():
    m = ModeloCostos.para("alpaca", spreads_bps={"SPY": 2.0}, deslizamiento_bps=1.0, coef_deslizamiento_vol=0.0,
                          costo_fx_fondeo=0.005)
    c = m.costo_orden("SPY", 10, 100.0)
    assert c.spread == pytest.approx(1000 * 1e-4)  # medio spread: 1 pb de 1,000
    assert c.deslizamiento == pytest.approx(1000 * 1e-4)
    assert m.costo_fx(1_100) == pytest.approx(5.5)
    m2 = ModeloCostos.para("alpaca", spreads_bps={}, spread_default_bps=0, deslizamiento_bps=1.0,
                           coef_deslizamiento_vol=0.1)
    assert m2.costo_orden("X", 10, 100.0, vol_diaria=0.01).deslizamiento == pytest.approx(1000 * (1 + 10) * 1e-4)


def test_motor_ibkr_1000_usd_una_accion_spy_paga_035():
    f = FuenteSintetica(["SPY"], "2020-01-01", "2020-03-31", semilla=1, precio_inicial=680.0, sigma=0.01)
    p = Panel.desde_fuente(f, ["SPY"], "2020-01-01", "2020-03-31")
    params = ParametrosRiesgo(tope_posicion_etf=1.0, tope_correlacion_portafolio=None, exigir_matriz_correlacion=False)
    cfg = ConfigBacktest(capital=1_000, costos=ModeloCostos.para("ibkr_tiered", costo_fx_fondeo=0.0),
                         rebalanceo="inicio", parametros_riesgo=params, topes_perdida=False)
    r = correr_backtest(lambda v: {"SPY": 0.9}, p, cfg)
    assert len(r.operaciones) == 1
    op = r.operaciones.iloc[0]
    assert op["cantidad"] == 1 and op["comision"] == pytest.approx(0.35)
    assert op["precio"] == p.apertura["SPY"].iloc[1]  # ejecuta en la apertura de t+1
    assert r.efectivo.iloc[1] == pytest.approx(1_000 - op["precio"] - op["total"])


PERFILES = st.sampled_from([IBKR_TIERED, IBKR_FIXED, ALPACA])


@settings(max_examples=300, deadline=None)
@given(PERFILES, st.floats(0.001, 5_000), st.floats(0.5, 3_000), st.floats(0, 0.08))
def test_propiedades_costos(perfil, q, precio, vol):
    m = ModeloCostos(broker=perfil)
    compra = m.costo_orden("SPY", q, precio, vol)
    venta = m.costo_orden("SPY", -q, precio, vol)
    assert compra.total >= 0 and venta.total >= 0
    assert venta.total >= compra.total - 1e-12  # la venta paga además la SEC
    mayor = m.costo_orden("SPY", q * 2, precio, vol)
    assert mayor.comision >= compra.comision - 1e-12  # comisión no decreciente en la cantidad
    if perfil.comisiones["US"].maximo_pct is not None:
        assert compra.comision <= 0.01 * q * precio + 1e-12
