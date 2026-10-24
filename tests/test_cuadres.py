"""Lógica pura de los scripts de cuadre (scripts/cuadres/*.py): sin Athena ni AWS."""

from __future__ import annotations

import importlib.util
import random
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


def cargar(nombre: str):
    spec = importlib.util.spec_from_file_location(f"cuadre_{nombre}", RAIZ / "scripts" / "cuadres" / f"{nombre}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pre = cargar("pre2016")
fred = cargar("fred")


def test_empalme_cuadra_y_lista_los_peores():
    filas = [{"ticker": "SPY", "fecha": f"2016-01-{d:02d}", "c_tiingo": 200.0, "c_alpaca": 200.1} for d in range(4, 30)]
    filas += [{"ticker": "NLR", "fecha": "2016-01-05", "c_tiingo": 50.0, "c_alpaca": 52.0}]
    r = pre.evaluar_empalme(filas)
    assert r["filas"] == 27 and r["pct_dentro"] == pytest.approx(100 * 26 / 27, abs=1e-3)
    assert not r["pasa"]  # 96.3 % < 99 %
    assert r["peores"][0]["ticker"] == "NLR" and r["dif_max_pct"] == pytest.approx(3.8462, abs=1e-3)
    assert pre.evaluar_empalme([])["pasa"] is False


def test_saltos_marcan_split_faltante_registrado_y_huecos():
    filas = [
        {"ticker": "AAPL", "fecha": "2014-06-09", "fecha_previa": "2014-06-06", "cierre": 93.7, "previo": 645.57, "factor": 7.0},
        {"ticker": "XYZ", "fecha": "2005-03-01", "fecha_previa": "2005-02-28", "cierre": 50.0, "previo": 100.0, "factor": 1.0},
        {"ticker": "VRT", "fecha": "2010-02-23", "fecha_previa": "2010-01-05", "cierre": 63.0, "previo": 100.0, "factor": 1.0},
    ]
    s = pre.clasificar_saltos(filas)
    assert s[0]["marcas"] == ["split_registrado(7)"]
    assert s[1]["marcas"] == ["posible_split_faltante(2:1)"] and s[1]["rendimiento_pct"] == -50.0
    assert s[2]["marcas"] == ["hueco_largo(49d)"]
    assert pre.lista_backfill([{"ticker": "SPY", "primera": "2016-01-04"}, {"ticker": "CRWV", "primera": "2025-03-28"}]) == ["SPY"]


def test_saltos_tras_correcciones_versionadas():
    """GOOGL (split manual 2:1) y XSD (barra dudosa) dejan de ser saltos; MRVL sigue pero marcado; un split de Tiingo
    se respeta; los datos son los crudos reales de esas fechas (doc 18)."""
    b = lambda t, f, c: {"ticker": t, "fecha": f, "cierre": c}  # noqa: E731
    barras = [b("GOOGL", "2014-04-02", 1135.10), b("GOOGL", "2014-04-03", 571.50),
              b("XSD", "2010-05-05", 47.59), b("XSD", "2010-05-06", 22.97), b("XSD", "2010-05-07", 45.39),
              b("MRVL", "2001-10-01", 13.0), b("MRVL", "2001-10-02", 13.0), b("MRVL", "2001-10-03", 18.31),
              b("NVDA", "2007-09-10", 75.0), b("NVDA", "2007-09-11", 50.5), b("NVDA", "2016-03-01", 1.0)]
    splits = [{"ticker": "NVDA", "fecha_ex": "2007-09-11", "factor_split": "1.49999925"}]
    sin = pre.saltos_corregidos(barras, splits, [])
    assert {(s["ticker"], s["fecha"]) for s in sin} == {("GOOGL", "2014-04-03"), ("XSD", "2010-05-06"),
                                                       ("XSD", "2010-05-07"), ("MRVL", "2001-10-03")}
    con = pre.saltos_corregidos(barras, splits, pre.leer_correcciones())
    assert [(s["ticker"], s["fecha"], s["fecha_previa"], s["marcas"]) for s in con] == [
        ("MRVL", "2001-10-03", "2001-10-01", ["salta_barra_dudosa"])]
    assert con[0]["rendimiento_pct"] == 40.85


def test_dgs10_contra_ief_correlacion_negativa():
    rnd = random.Random(7)
    fechas = [f"2020-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, 29)]
    tasa, ief, precio, y = {}, [], 100.0, 1.5
    for i, f in enumerate(fechas):
        dy = rnd.gauss(0, 0.05)
        y += dy
        precio *= 1 - 8 * dy / 100 + rnd.gauss(0, 0.0005)  # duración ~8 + ruido
        tasa[f] = y
        # split 2:1 a mitad de año: el crudo cae a la mitad y el factor lo corrige
        factor = 2.0 if f == "2020-07-01" else 1.0
        ief.append({"fecha": f, "cierre": precio / (2.0 if f >= "2020-07-01" else 1.0), "factor": factor})
    del tasa["2020-03-03"]  # un día sin tasa: no se compara a través del hueco
    r = fred.evaluar_dgs10_ief(tasa, ief)
    assert r["pasa"] and r["correlacion"] < -0.9 and r["dias"] == len(fechas) - 3
    assert r["por_anio"]["2020"]["dias"] == r["dias"]


def test_pendiente_contra_si_misma():
    d10 = {"2020-01-02": 1.88, "2020-01-03": 1.80}
    d2 = {"2020-01-02": 1.58, "2020-01-03": 1.53}
    t = {"2020-01-02": 0.30, "2020-01-03": 0.30}
    r = fred.evaluar_pendiente(d10, d2, t)
    assert r["dias"] == 2 and r["pct_dentro"] == 50.0 and r["dif_max"] == pytest.approx(0.03) and not r["pasa"]
    assert fred.pearson([1, 2, 3], [3, 2, 1]) == pytest.approx(-1.0)
