"""Sorpresa S, guía vigente, exclusiones y verificación de la serie (cifras sintéticas, no de mercado)."""

import datetime as dt

import pytest

from eslabon.experimentos.f01.eventos import (GuiaTrimestral, construir_eventos, guia_ntd_millones,
                                              resumen_entrenamiento, sorpresa, trimestre_de)
from eslabon.experimentos.f01.t0 import TZ_NY
from eslabon.experimentos.f01.verificacion import comparar, mayores_diferencias


def et(*a):
    return dt.datetime(*a, tzinfo=TZ_NY)


def test_trimestre_y_mes():
    assert trimestre_de("2026-01") == ("2026Q1", 1)
    assert trimestre_de("2026-08") == ("2026Q3", 2)
    assert trimestre_de("2026-12") == ("2026Q4", 3)


def test_sorpresa_formula():
    # guía 300,000 M NT$ por trimestre; mes 2 con 210,000 acumulado -> 210,000 / 200,000 - 1 = 5 %
    assert sorpresa(210_000, 300_000, 2) == pytest.approx(0.05)
    assert sorpresa(100_000, 300_000, 1) == pytest.approx(0.0)
    with pytest.raises(ValueError):
        sorpresa(1, 1, 4)


def test_guia_ntd_punto_medio_por_tipo_de_cambio():
    g = GuiaTrimestral("2026Q3", et(2026, 7, 16, 6, 0), 10.0, 12.0, "USD", 30.0)
    assert guia_ntd_millones(g) == pytest.approx(330_000.0)
    assert guia_ntd_millones(GuiaTrimestral("2016Q1", et(2016, 1, 14, 6, 50), 201, 204, "TWD", 32.5)) is None


G = [GuiaTrimestral("2026Q2", et(2026, 4, 16, 6, 0), 9.0, 11.0, "USD", 30.0),
     GuiaTrimestral("2026Q3", et(2026, 7, 16, 11, 45), 10.0, 12.0, "USD", 30.0)]


def _com(ingreso, t0):
    return {"ingreso_ntd_millones": ingreso, "t0": t0, "motivo_sin_t0": "" if t0 else "no_encontrada"}


def test_construir_eventos_acumulado_y_exclusiones():
    com = {
        "2026-06": _com(100_000, dt.date(2026, 7, 10)),   # guía vigente = 2026Q2 (publicada 04-16)
        "2026-07": _com(110_000, dt.date(2026, 8, 10)),
        "2026-08": _com(110_000, dt.date(2026, 9, 10)),
        "2026-09": _com(115_000, None),                    # sin fecha -> excluido
    }
    ev = {e["periodo"]: e for e in construir_eventos(com, G)}
    # 2026-06 es mes 3 de Q2, pero falta abril y mayo -> acumulado incompleto
    assert ev["2026-06"]["excluido"] and "acumulado_incompleto" in ev["2026-06"]["motivo_exclusion"]
    assert ev["2026-07"]["S"] == pytest.approx(110_000 / 110_000 - 1)
    assert ev["2026-08"]["ingreso_acumulado_trimestre_ntd"] == 220_000
    assert ev["2026-08"]["S"] == pytest.approx(220_000 / (330_000 * 2 / 3) - 1)
    assert ev["2026-09"]["excluido"] and ev["2026-09"]["motivo_exclusion"].startswith("sin_fecha")


def test_guia_aceptada_despues_de_la_apertura_de_t0_no_es_vigente():
    # guía Q3 aceptada 11:45 ET del 16-jul: para t0 = 16-jul (apertura 9:30) todavía rige la de Q2
    e = construir_eventos({"2026-07": _com(110_000, dt.date(2026, 7, 16))}, G)[0]
    assert e["excluido"] and "vigente_es_de_2026Q2" in e["motivo_exclusion"]
    # aceptada 06:00 ET (antes de abrir) sí rige ese mismo día
    g2 = [GuiaTrimestral("2026Q3", et(2026, 7, 16, 6, 0), 10.0, 12.0, "USD", 30.0)]
    assert not construir_eventos({"2026-07": _com(110_000, dt.date(2026, 7, 16))}, g2)[0]["excluido"]


def test_sin_guia_y_guia_en_ntd():
    e = construir_eventos({"2016-01": _com(77_000, dt.date(2016, 2, 10))}, [])[0]
    assert e["motivo_exclusion"] == "sin_guia"
    g_ntd = [GuiaTrimestral("2016Q1", et(2016, 1, 14, 6, 50), 201, 204, "TWD", 32.5)]
    e2 = construir_eventos({"2016-01": _com(77_000, dt.date(2016, 2, 10))}, g_ntd)[0]
    assert e2["excluido"] and "decision_pendiente" in e2["motivo_exclusion"]


def test_resumen_solo_entrenamiento():
    evs = [{"periodo": "2016-05", "S": 0.1}, {"periodo": "2021-12", "S": 0.3}, {"periodo": "2022-01", "S": 9.0},
           {"periodo": "2017-01", "S": None}]
    r = resumen_entrenamiento(evs)
    assert r["n"] == 2 and r["media"] == pytest.approx(0.2)


def test_verificacion_umbral():
    hist = {"2026-08": 515_000.0, "2026-09": 511_857.0}
    assert comparar(hist, {"2026-09": 511_860.0})["decision"] == "serie_historica_aceptable"
    r = comparar(hist, {"2026-08": 500_000.0, "2026-09": 511_860.0})
    assert r["decision"] == "usar_solo_comunicados" and r["periodo_dif_max"] == "2026-08"
    assert comparar(hist, {})["decision"] == "sin_comparacion"
    assert mayores_diferencias(hist, {"2026-08": 500_000.0, "2026-09": 511_860.0}, 1)[0]["periodo"] == "2026-08"
