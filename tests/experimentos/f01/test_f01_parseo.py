"""Parseo de comunicados de TSMC. El ejemplo mensual reproduce el formato del comunicado de sep-2026
(cifras verificadas por el escéptico en https://pr.tsmc.com/english/news/3343); el texto exacto es sintético."""

import datetime as dt

import pytest

from eslabon.experimentos.f01.parseo import fecha_dateline, parse_guia, parse_mensual

MENSUAL = """TSMC Reports September 2026 Revenue
HSINCHU, Taiwan, R.O.C. - Oct. 8, 2026 - TSMC (TWSE: 2330, NYSE: TSM) today announced its net revenue for
September 2026: On a consolidated basis, revenue for September 2026 was approximately NT$511.86 billion, a decrease
of 0.6 percent from August 2026 and an increase of 54.6 percent from September 2025."""

GUIA_USD = """Based on the Company's current business outlook, management expects: Revenue to be between US$32.2
billion and US$33.4 billion; Gross profit margin ... based on the exchange rate assumption of 1 US dollar to 30.5 NT
dollars."""

GUIA_NTD = """Revenue is expected to be between NT$ 201 billion and NT$ 204 billion, based on the exchange rate
assumption of 1 US dollar to 32.5 NT dollars."""


def test_mensual_cifra_y_fecha():
    c = parse_mensual(MENSUAL)
    assert c.periodo == "2026-09"
    assert c.ingreso_ntd_millones == pytest.approx(511860.0)
    assert c.fecha_publicacion == dt.date(2026, 10, 8)
    assert c.hora_publicacion is None


def test_mensual_con_hora_emitida():
    c = parse_mensual("Issued on: 2026/10/08 14:30 " + MENSUAL)
    assert c.hora_publicacion == dt.time(14, 30)
    assert c.fecha_publicacion == dt.date(2026, 10, 8)


def test_mensual_formato_viejo_con_espacio_y_mes_largo():
    c = parse_mensual("HSINCHU, Taiwan, R.O.C. - February 10, 2016 - ... revenue for January 2016 was "
                      "approximately NT$ 77.17 billion, a decrease of ...")
    assert (c.periodo, c.ingreso_ntd_millones, c.fecha_publicacion) == ("2016-01", 77170.0, dt.date(2016, 2, 10))


def test_mensual_sin_patron_falla():
    with pytest.raises(ValueError):
        parse_mensual("TSMC announces new fab")


def test_guia_usd_y_ntd():
    g = parse_guia(GUIA_USD)
    assert (g.ingreso_min, g.ingreso_max, g.moneda, g.tipo_cambio) == (32.2, 33.4, "USD", 30.5)
    g2 = parse_guia(GUIA_NTD)
    assert (g2.moneda, g2.ingreso_min, g2.tipo_cambio) == ("TWD", 201.0, 32.5)


def test_dateline_numerica():
    assert fecha_dateline("Issued on 2024/06/07") == dt.date(2024, 6, 7)
