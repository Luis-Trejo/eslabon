"""t0 = primera sesión NYSE cuya apertura (9:30 ET) es posterior a la publicación (Taiwán UTC+8)."""

import datetime as dt

import pytest

from eslabon.experimentos.f01.t0 import TZ_TAIWAN, t0_desde_publicacion, t0_solo_fecha
from eslabon.silver.calendario import CalendarioFijo


def _habiles(inicio, fin, feriados=()):
    d, out = inicio, set()
    while d <= fin:
        if d.weekday() < 5 and d not in feriados:
            out.add(d)
        d += dt.timedelta(days=1)
    return CalendarioFijo(out)


def tw(*a):
    return dt.datetime(*a, tzinfo=TZ_TAIWAN)


CAL = _habiles(dt.date(2025, 1, 1), dt.date(2026, 12, 31), feriados={dt.date(2025, 7, 4), dt.date(2026, 1, 19)})


def test_tarde_en_taiwan_es_madrugada_en_ny_mismo_dia():
    # jueves 2026-10-08 14:30 TW = 02:30 EDT del mismo jueves -> t0 = ese jueves
    assert t0_desde_publicacion(tw(2026, 10, 8, 14, 30), CAL) == dt.date(2026, 10, 8)


def test_fin_de_semana():
    # sábado 2026-10-10 14:00 TW -> lunes 2026-10-12
    assert t0_desde_publicacion(tw(2026, 10, 10, 14, 0), CAL) == dt.date(2026, 10, 12)


def test_feriado_nyse():
    # viernes 2025-07-04 (Independence Day) -> lunes 2025-07-07
    assert t0_desde_publicacion(tw(2025, 7, 4, 14, 0), CAL) == dt.date(2025, 7, 7)
    # lunes 2026-01-19 (MLK) -> martes
    assert t0_desde_publicacion(tw(2026, 1, 19, 14, 0), CAL) == dt.date(2026, 1, 20)


def test_diferencia_horaria_y_horario_de_verano():
    # 22:00 TW con EDT (UTC-4) = 10:00 ET, ya abrió -> siguiente sesión
    assert t0_desde_publicacion(tw(2026, 10, 8, 22, 0), CAL) == dt.date(2026, 10, 9)
    # 22:00 TW con EST (UTC-5) = 09:00 ET, antes de abrir -> mismo día
    assert t0_desde_publicacion(tw(2026, 1, 8, 22, 0), CAL) == dt.date(2026, 1, 8)
    # exactamente a la apertura no cuenta como "posterior": 21:30 TW EDT = 09:30 ET -> siguiente sesión
    assert t0_desde_publicacion(tw(2026, 10, 8, 21, 30), CAL) == dt.date(2026, 10, 9)


def test_solo_fecha_reglas():
    # conservadora: 23:59:59 TW = 11:59 EDT -> pierde el día del anuncio
    assert t0_solo_fecha(dt.date(2026, 10, 8), CAL) == dt.date(2026, 10, 9)
    assert t0_solo_fecha(dt.date(2026, 10, 8), CAL, "hora_tipica", dt.time(14, 30)) == dt.date(2026, 10, 8)
    with pytest.raises(ValueError):
        t0_solo_fecha(dt.date(2026, 10, 8), CAL, "hora_tipica")


def test_exige_zona_horaria():
    with pytest.raises(ValueError):
        t0_desde_publicacion(dt.datetime(2026, 10, 8, 14, 30), CAL)


def test_calendario_xnys_real():
    pytest.importorskip("exchange_calendars")
    from eslabon.silver.calendario import CalendarioXNYS

    cal = CalendarioXNYS("2015-01-01")
    # jueves de Acción de Gracias 2025-11-27 -> viernes 2025-11-28 (sesión corta, abre 9:30)
    assert t0_desde_publicacion(tw(2025, 11, 27, 14, 0), cal) == dt.date(2025, 11, 28)
