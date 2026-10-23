import numpy as np
import pandas as pd
import pytest

from eslabon.experimentos.f01 import prueba


def _acciones(filas):
    return pd.DataFrame(filas, columns=["fecha_ex", "factor_split", "dividendo"]).assign(
        fecha_ex=lambda d: pd.to_datetime(d["fecha_ex"]))


def test_indice_total_split_y_dividendo():
    fechas = pd.to_datetime(["2024-03-05", "2024-03-06", "2024-03-07", "2024-03-08"])
    cierres = pd.Series([300.0, 303.0, 102.0, 100.0], index=fechas)
    acc = _acciones([("2024-03-07", 3.0, 0.0), ("2024-03-08", 1.0, 1.0)])
    tr = prueba.indice_total(cierres, acc)
    assert tr.iloc[1] == pytest.approx(1.01)
    assert tr.iloc[2] == pytest.approx(1.01 * 3 * 102 / 303)
    assert tr.iloc[3] == pytest.approx(tr.iloc[2] * 101 / 102)


def test_indice_total_ex_en_dia_sin_sesion_va_a_la_siguiente():
    fechas = pd.to_datetime(["2024-03-08", "2024-03-11"])
    cierres = pd.Series([100.0, 99.0], index=fechas)
    tr = prueba.indice_total(cierres, _acciones([("2024-03-09", 1.0, 1.0)]))
    assert tr.iloc[1] == pytest.approx(1.0)


def _tr_sintetico(n=120):
    fechas = pd.bdate_range("2024-01-01", periods=n)
    soxx = pd.Series(np.cumprod(np.full(n, 1.01)), index=fechas)
    spy = pd.Series(np.cumprod(np.full(n, 1.0)), index=fechas)
    return pd.DataFrame({"SOXX": soxx, "SPY": spy, "SMH": soxx})


def test_variables_ventanas_exactas():
    tr = _tr_sintetico()
    ev = pd.DataFrame({"t0": [tr.index[50]]})
    v = prueba.variables(ev, tr, horizonte=21)
    # cierre t0-1 -> cierre t0+20: 21 rendimientos diarios de 1 % en SOXX, 0 en SPY
    assert v.loc[0, "Y"] == pytest.approx(1.01 ** 21 - 1)
    assert v.loc[0, "C"] == pytest.approx(1.01 ** 21 - 1)
    v5 = prueba.variables(ev, tr, horizonte=5)
    assert v5.loc[0, "Y"] == pytest.approx(1.01 ** 5 - 1)


def test_variables_sin_precio_suficiente_da_none():
    tr = _tr_sintetico(60)
    ev = pd.DataFrame({"t0": [tr.index[50], tr.index[10]]})
    v = prueba.variables(ev, tr)
    assert v.loc[0, "Y"] is None or pd.isna(v.loc[0, "Y"])  # t0+20 fuera
    assert v.loc[1, "C"] is None or pd.isna(v.loc[1, "C"])  # t0-22 fuera


def test_variables_t0_que_no_es_sesion_falla():
    tr = _tr_sintetico()
    with pytest.raises(ValueError):
        prueba.variables(pd.DataFrame({"t0": [pd.Timestamp("2024-01-06")]}), tr)  # sábado


def test_desplazamientos_salen_de_la_semilla_y_del_rango():
    sel = sorted(np.random.default_rng(prueba.SEMILLA).choice(prueba.CANDIDATOS_PLACEBO, 20, replace=False).tolist())
    assert sel == prueba.DESPLAZAMIENTOS
    assert all(10 <= abs(d) <= 40 for d in prueba.DESPLAZAMIENTOS)
    assert len(set(prueba.DESPLAZAMIENTOS)) == 20


def test_regresion_recupera_pendiente():
    rng = np.random.default_rng(5)
    n = 80
    df = pd.DataFrame({"S_std": rng.normal(size=n), "C": rng.normal(scale=0.05, size=n)})
    df["Y"] = 0.002 + 0.02 * df["S_std"] - 0.1 * df["C"] + rng.normal(scale=0.005, size=n)
    r = prueba.regresion(df)
    assert r.b == pytest.approx(0.02, abs=0.003)
    assert r.p_b < 0.001
