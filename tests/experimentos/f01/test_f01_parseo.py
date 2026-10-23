"""Parseo de 6-K reales de TSMC (fixtures recortados de EDGAR, solo el texto relevante; sin precios)."""

import datetime as dt
from pathlib import Path

import pytest

from eslabon.experimentos.f01.parseo import (es_mensual, fecha_dateline, parse_guia, parse_mensual, tiene_guia)

FIX = Path(__file__).parent / "fixtures"


def leer(nombre):
    return (FIX / nombre).read_text(encoding="utf-8")


def test_mensual_2026_09_real():
    t = leer("6k_mensual_2026-09.txt")  # 0001046179-26-000680
    assert es_mensual(t)
    c = parse_mensual(t)
    assert c.periodo == "2026-09"
    assert c.ingreso_ntd_millones == 511857  # tabla en millones (exacta)
    assert c.ingreso_texto_millones == pytest.approx(511860.0)
    assert c.fuente_cifra == "tabla"
    assert c.fecha_publicacion == dt.date(2026, 10, 8)


def test_mensual_2015_12_real_plural():
    t = leer("6k_mensual_2015-12.txt")  # 0001193125-16-423942: "revenues ... were approximately"
    c = parse_mensual(t)
    assert (c.periodo, c.ingreso_ntd_millones, c.fecha_publicacion) == ("2015-12", 58347, dt.date(2016, 1, 8))


def test_guia_trimestral_real_usd():
    t = leer("6k_guia_2026Q4_usd.txt")
    assert tiene_guia(t) and not es_mensual(t)
    g = parse_guia(t)
    assert g.moneda == "USD" and g.trimestre == "2026Q4"
    assert g.ingreso_min < g.ingreso_max and g.tipo_cambio and 20 < g.tipo_cambio < 40


def test_guia_trimestral_real_ntd_2016():
    g = parse_guia(leer("6k_guia_2016Q1_ntd.txt"))  # 0001193125-16-429401
    assert (g.trimestre, g.moneda, g.ingreso_min, g.ingreso_max, g.tipo_cambio) == ("2016Q1", "TWD", 198, 201, 32.5)


def test_guia_usd_2017_tipo_de_cambio_despues_del_rango():
    g = parse_guia(leer("6k_guia_2017Q3_usd.txt"))  # 0001193125-17-227282, primera guía en US$
    assert (g.trimestre, g.moneda, g.ingreso_min, g.ingreso_max, g.tipo_cambio) == ("2017Q3", "USD", 8.12, 8.22, 30.3)


def test_guia_desde_lamina_de_presentacion():
    # recorte real de la presentación 4Q23 (0001046179-24-000005)
    t = ("TSMC Property 1Q24 Guidance Revenue to be between US$18.0 billion and US$18.8 billion Based on our current "
         "business outlook, management expects: And, based on the exchange rate assumption of 1 US dollar to 31.1 NT "
         "dollars, management expects: Gross profit margin to be between 52% and")
    g = parse_guia(t)
    assert (g.trimestre, g.ingreso_min, g.ingreso_max, g.tipo_cambio) == ("2024Q1", 18.0, 18.8, 31.1)


def test_tabla_y_texto_que_no_cuadran_fallan():
    t = leer("6k_mensual_2026-09.txt").replace("511,857", "411,857")
    with pytest.raises(ValueError):
        parse_mensual(t)


def test_no_mensual():
    assert not es_mensual("TSMC Board of Directors Meeting Resolutions")
    with pytest.raises(ValueError):
        parse_mensual("TSMC announces new fab")


def test_dateline():
    assert fecha_dateline("Hsinchu, Taiwan, R.O.C., January 14, 2016 - TSMC") == dt.date(2016, 1, 14)
