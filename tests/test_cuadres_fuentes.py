"""Lógica de los cuadres de SEC, Banxico e identidad con datos falsos (sin Athena)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


def cargar(nombre: str):
    spec = importlib.util.spec_from_file_location(f"cuadre_{nombre}", RAIZ / "scripts" / "cuadres" / f"{nombre}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sec = cargar("sec")
banxico = cargar("banxico")
identidad = cargar("identidad")


# ------------------------------------------------------------------ SEC
def _xbrl(c, valor=None, accn=None):
    return {"ticker": c["ticker"], "concepto": c["concepto"], "inicio": c["inicio"], "fin": c["fin"],
            "valor": valor if valor is not None else c["valor"], "accn": accn or c["accn"]}


def test_xbrl_cuadra_contra_10k_y_detecta_errores():
    ok = sec.evaluar_xbrl([_xbrl(c) for c in sec.CONOCIDOS])
    assert ok["pasa"] and ok["dif_max_pct"] == 0 and ok["comparados"] == 2
    malo = sec.evaluar_xbrl([_xbrl(sec.CONOCIDOS[0], valor=61e9), _xbrl(sec.CONOCIDOS[1])])
    assert not malo["pasa"] and malo["dif_max_pct"] > 0
    # Si silver trajera el accn de un filing posterior como "primera publicación", no pasa aunque la cifra coincida.
    otro = sec.evaluar_xbrl([_xbrl(sec.CONOCIDOS[0], accn="0001045810-25-000023"), _xbrl(sec.CONOCIDOS[1])])
    assert not otro["pasa"]
    falta = sec.evaluar_xbrl([_xbrl(sec.CONOCIDOS[1])])
    assert not falta["pasa"] and "0 filas" in falta["detalle"][0]["motivo"]
    assert "NVDA" in sec.condiciones_xbrl(sec.CONOCIDOS) and " OR " in sec.condiciones_xbrl(sec.CONOCIDOS)


def test_form4_sin_presentaciones_antes_de_operar():
    total = {"filas": "10", "filings": "4", "sin_fecha_operacion": "1", "sin_fecha_presentacion": "0", "emisor_distinto": "2",
             "mediana_dias_a_presentar": "2", "p99_dias_a_presentar": "30"}
    assert sec.evaluar_form4([], total)["pasa"]
    r = sec.evaluar_form4([{"ticker": "NVDA", "accn": "a"}, {"ticker": "NVDA", "accn": "b"}], total)
    assert not r["pasa"] and r["por_ticker"] == {"NVDA": 2} and r["presentado_antes_de_operar"] == 2
    assert not sec.evaluar_form4([], {"filas": "0"})["pasa"]  # sin datos no pasa


def test_filed_contra_fecha_del_filing_y_horas_json():
    assert sec.evaluar_filed({"hechos": "10", "sin_filing": "2", "filed_distinto": "0"}) == {
        "hechos": 10, "sin_filing": 2, "filed_distinto": 0, "pct_igual": 100.0, "pasa": True}
    assert not sec.evaluar_filed({"hechos": "10", "sin_filing": "0", "filed_distinto": "1"})["pasa"]
    h = sec.evaluar_horas([{"minutos": "0", "filings": "7"}, {"minutos": "240", "filings": "3"}])
    assert h["pct_exacto"] == 70.0 and h["minutos_json_menos_encabezado"][240] == 3


# ------------------------------------------------------------------ Banxico
def test_fix_contra_dexmxus_reporta_diferencia():
    fix = {f"2020-01-{d:02d}": 19.0 for d in range(1, 21)}
    dex = {**fix, "2020-01-05": 19.5, "2020-01-06": 19.05, "2099-01-01": 1.0}
    r = banxico.evaluar_fix_contra_fred(fix, dex)
    assert r["dias"] == 20 and r["pct_dentro"] == 95.0 and r["fecha_dif_max"] == "2020-01-05"
    assert r["dif_max_pct"] == pytest.approx(abs(19 / 19.5 - 1) * 100, abs=1e-3) and not r["pasa"]
    assert banxico.evaluar_fix_contra_fred(fix, {**fix})["pasa"]
    assert banxico.evaluar_fix_contra_fred(fix, {})["pasa"] is False


def test_para_pagos_es_el_fix_de_dos_dias_habiles_antes():
    # Filas reales de la página de Banxico (2026-10-26 a 28).
    fix = {"2026-10-26": 18.5798, "2026-10-27": 18.6525, "2026-10-28": 18.6673}
    pagos = {"2026-10-28": 18.5798}
    r = banxico.evaluar_para_pagos(fix, pagos)
    assert r["comparados"] == 1 and r["pct_igual"] == 100.0 and r["pasa"]
    assert r["por_decada"] == {"2020s": 100.0}
    malo = banxico.evaluar_para_pagos(fix, {"2026-10-28": 18.6525})
    assert not malo["pasa"] and malo["primera_diferencia_desde_2000"] == "2026-10-28"
    assert banxico.evaluar_para_pagos(fix, {})["pasa"] is False


def test_pit_del_fix():
    filas = [{"serie": "SF43718", "imposibles": "0", "mismo_dia": "0", "rezago_max_dias": "5"},
             {"serie": "SF60653", "imposibles": "0", "mismo_dia": "100", "rezago_max_dias": "0"}]
    assert banxico.evaluar_pit(filas)["pasa"]
    assert not banxico.evaluar_pit([{**filas[0], "mismo_dia": "1"}])["pasa"]  # el FIX no se conoce antes del DOF
    assert not banxico.evaluar_pit([{**filas[0], "imposibles": "1"}])["pasa"]
    assert not banxico.evaluar_pit([])["pasa"]


# ------------------------------------------------------------------ identidad
def _v(ticker, figi, clase, nombre, estado="mapeado", motivo=None):
    return {"ticker": ticker, "figi": figi, "share_class_figi": clase, "nombre": nombre, "estado": estado, "motivo": motivo}


COHR = _v("COHR", "BBG000BLW102", "BBG001S5S6N6", "COHERENT CORP")
GOOGL = _v("GOOGL", "BBG009S39JX6", "BBG009S39JY5", "ALPHABET INC-CL A")
GOOG = _v("GOOG", "BBG009S3NB30", "BBG009S3NB21", "ALPHABET INC-CL C")
FILINGS = [{"cik": "820318", "nombre_en_filing": "II-VI INC", "filings": "100", "desde": "2016-01-01", "hasta": "2022-06-30"},
           {"cik": "820318", "nombre_en_filing": "COHERENT CORP.", "filings": "50", "desde": "2022-09-01", "hasta": "2026-10-01"}]


def test_cobertura_72_de_72_o_motivo_por_faltante():
    r = identidad.evaluar_cobertura([COHR, GOOGL], ["COHR", "GOOGL"])
    assert r["pasa"] and r["mapeados"] == 2 and not r["faltantes"]
    con_motivo = identidad.evaluar_cobertura([COHR, _v("IIVI", None, None, None, "sin_mapeo", "No identifier found.")], ["COHR", "IIVI"])
    assert con_motivo["pasa"] and con_motivo["faltantes"] == [{"ticker": "IIVI", "motivo": "No identifier found."}]
    sin = identidad.evaluar_cobertura([COHR], ["COHR", "NVDA"])
    assert not sin["pasa"] and sin["faltantes"][0]["motivo"] == "sin fila en silver"
    assert len(identidad.tickers_universo()) == 72
    assert identidad.evaluar_cobertura([COHR, COHR], ["COHR"])["tickers_con_varios_figi"] == ["COHR"]


def test_cohr_es_ii_vi_no_coherent_inc():
    assert identidad.evaluar_cohr([COHR], FILINGS)["pasa"]
    assert not identidad.evaluar_cohr([COHR], [{**FILINGS[0], "cik": "21510"}, FILINGS[1]])["pasa"]  # Coherent Inc. original
    assert not identidad.evaluar_cohr([COHR], [{**FILINGS[0], "nombre_en_filing": "COHERENT INC"}, FILINGS[1]])["pasa"]
    assert not identidad.evaluar_cohr([{**COHR, "figi": "OTRO"}], FILINGS)["pasa"]
    assert not identidad.evaluar_cohr([], FILINGS)["pasa"]
    assert not identidad.evaluar_cohr([COHR], [FILINGS[1]])["pasa"]  # sin historia pre-2022 no se puede afirmar


def test_googl_y_goog_son_valores_distintos():
    assert identidad.evaluar_clases_google([GOOGL, GOOG])["pasa"]
    assert not identidad.evaluar_clases_google([GOOGL])["pasa"]
    assert not identidad.evaluar_clases_google([GOOGL, {**GOOG, "share_class_figi": GOOGL["share_class_figi"]}])["pasa"]


def test_nombres_contra_sec_informativo():
    r = identidad.evaluar_nombres([COHR, GOOGL], [{"ticker": "COHR", "nombre": "COHERENT CORP."}, {"ticker": "GOOGL", "nombre": "Otra Cosa"},
                                                  {"ticker": "ZZZ", "nombre": "x"}])
    assert r["comparados"] == 2 and r["coinciden"] == 1 and r["distintos"][0]["ticker"] == "GOOGL"
