"""Pruebas de datos: credenciales, fuente sintética, ajuste propio y vista point-in-time."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from eslabon.datos import (
    FuenteAlpaca,
    FuenteSintetica,
    FuenteTiingo,
    Panel,
    SinCredenciales,
    ajustar,
    validar_barras,
)

U = ["AAA", "BBB", "CCC"]
SPLITS = {("AAA", "2016-03-01"): 2.0, ("BBB", "2016-09-01"): 3.0}
DIVS = {("AAA", "2016-06-01"): 0.02, ("CCC", "2016-04-01"): 0.01, ("CCC", "2016-10-03"): 0.015}


@lru_cache(maxsize=None)
def panel_base() -> Panel:
    f = FuenteSintetica(U, "2016-01-01", "2016-12-30", semilla=3, splits=SPLITS, dividendos=DIVS,
                        inicio_cotizacion={"CCC": "2016-02-01"})
    return Panel.desde_fuente(f, U, "2016-01-01", "2016-12-30")


# ------------------------------------------------------------------ credenciales

def test_tiingo_sin_llave_falla_claro():
    with pytest.raises(SinCredenciales, match="TIINGO_API_KEY"):
        FuenteTiingo(entorno={})


def test_alpaca_dice_cuales_faltan_y_no_muestra_valores():
    with pytest.raises(SinCredenciales) as exc:
        FuenteAlpaca(entorno={"APCA_API_KEY_ID": "secreto-123"})
    assert "APCA_API_SECRET_KEY" in str(exc.value)
    assert "secreto-123" not in str(exc.value)


def test_con_llaves_no_se_imprimen_y_nombres_eslabon_tienen_prioridad():
    t = FuenteTiingo(entorno={"TIINGO_API_KEY": "llave-xyz"})
    a = FuenteAlpaca(entorno={"APCA_API_KEY_ID": "id-1", "APCA_API_SECRET_KEY": "sec-2"})
    assert "llave-xyz" not in repr(t) and "sec-2" not in repr(a)
    t2 = FuenteTiingo(entorno={"ESLABON_TIINGO_TOKEN": "propia", "TIINGO_API_KEY": "estandar"})
    assert t2._llave == "propia"
    # Modo bronze: no pide credenciales.
    FuenteTiingo(entorno={}, bronze=object())
    FuenteAlpaca(entorno={}, bronze=object())


# ------------------------------------------------------------------ sintética y validación

def test_sintetica_determinista_y_valida():
    a = FuenteSintetica(U, "2016-01-01", "2016-03-31", semilla=7)
    b = FuenteSintetica(U, "2016-01-01", "2016-03-31", semilla=7)
    ba = a.barras_crudas(U, "2016-01-01", "2016-03-31")
    pd.testing.assert_frame_equal(ba, b.barras_crudas(U, "2016-01-01", "2016-03-31"))
    validar_barras(ba)


def test_validar_barras_detecta_problemas():
    b = FuenteSintetica(["AAA"], "2016-01-01", "2016-01-29").barras_crudas(["AAA"], "2016-01-01", "2016-01-29")
    with pytest.raises(ValueError, match="duplicadas"):
        validar_barras(pd.concat([b, b.iloc[:1]]))
    malo = b.copy()
    malo.loc[0, "cierre"] = -1.0
    with pytest.raises(ValueError, match="no positivos"):
        validar_barras(malo)
    malo = b.copy()
    malo.loc[0, "maximo"] = malo.loc[0, "minimo"] * 0.5
    with pytest.raises(ValueError, match="máximo"):
        validar_barras(malo)


def test_inicio_de_cotizacion_deja_nan_antes():
    p = panel_base()
    assert p.cierre["CCC"].loc[:"2016-01-29"].isna().all()
    assert p.cierre["CCC"].loc["2016-02-01":].notna().all()


# ------------------------------------------------------------------ ajuste

def test_split_crudo_cae_y_ajustado_es_continuo():
    p = panel_base()
    t = pd.Timestamp("2016-03-01")
    previo = p.cierre.index[p.cierre.index.get_loc(t) - 1]
    crudo = p.cierre["AAA"]
    assert crudo[t] / crudo[previo] < 0.7  # cayó por el split 2:1
    aj = p.ajustado("cierre")["AAA"]
    esperado = 2.0 * crudo[t] / crudo[previo]
    assert aj[t] / aj[previo] == pytest.approx(esperado, rel=1e-12)
    assert 0.9 < esperado < 1.1


def test_dividendo_ajustado_es_rendimiento_total():
    p = panel_base()
    t = pd.Timestamp("2016-06-01")
    previo = p.cierre.index[p.cierre.index.get_loc(t) - 1]
    d = p.dividendo.loc[t, "AAA"]
    assert d > 0
    aj = p.ajustado("cierre")["AAA"]
    total = (p.cierre.loc[t, "AAA"] + d) / p.cierre.loc[previo, "AAA"]
    assert aj[t] / aj[previo] == pytest.approx(total, rel=1e-12)
    assert aj.iloc[-1] == pytest.approx(p.cierre["AAA"].iloc[-1])  # último día sin ajuste


@settings(max_examples=40, deadline=None)
@given(st.integers(min_value=5, max_value=250))
def test_vista_point_in_time_igual_a_ajustar_solo_con_lo_conocido(pos):
    p = panel_base()
    t = p.fechas[pos]
    v = p.vista(t)
    assert v.cierre.index.max() == t and (v.cierre.index <= t).all()
    for marco in (v.apertura, v.maximo, v.minimo, v.volumen, v.cierre_crudo):
        assert marco.index.max() == t
    corto = p.truncar(t)
    esperado = ajustar(corto.cierre, corto.split, corto.dividendo)
    pd.testing.assert_frame_equal(v.cierre, esperado, check_freq=False, rtol=1e-12, atol=0)


def test_acciones_en_fecha_sin_sesion_fallan():
    f = FuenteSintetica(["AAA"], "2016-01-01", "2016-01-29")
    barras = f.barras_crudas(["AAA"], "2016-01-01", "2016-01-29")
    acc = pd.DataFrame({"fecha": [pd.Timestamp("2016-01-09")], "simbolo": ["AAA"], "split": [2.0], "dividendo": [0.0]})
    with pytest.raises(ValueError, match="sin sesión"):
        Panel.desde_largo(barras, acc)
