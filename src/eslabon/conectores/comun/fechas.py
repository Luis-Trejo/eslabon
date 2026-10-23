"""Fechas de mercado (ET) para los conectores. Solo biblioteca estándar (zoneinfo)."""

from __future__ import annotations

import datetime as dt

try:
    from zoneinfo import ZoneInfo

    ET = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover - sin base de zonas (Windows sin tzdata): no debería pasar en Lambda
    ET = None


def zona_et():
    if ET is None:
        raise RuntimeError("falta la base de zonas horarias (instala tzdata)")
    return ET


def fecha_et(ahora: dt.datetime) -> dt.date:
    """Fecha en Nueva York de un instante."""
    return ahora.astimezone(zona_et()).date()


def iso_utc(instante: dt.datetime) -> str:
    return instante.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def inicio_dia_et(fecha: dt.date) -> dt.datetime:
    return dt.datetime.combine(fecha, dt.time(0, 0), tzinfo=zona_et())


def fin_dia_et(fecha: dt.date) -> dt.datetime:
    return dt.datetime.combine(fecha, dt.time(23, 59, 59), tzinfo=zona_et())


def parse_fecha(texto: str) -> dt.date:
    return dt.date.fromisoformat(str(texto)[:10])


def rangos_anuales(desde: dt.date, hasta: dt.date) -> list[tuple[dt.date, dt.date]]:
    """[(desde, 31-dic), (1-ene, 31-dic), ..., (1-ene, hasta)]."""
    if hasta < desde:
        return []
    rangos = []
    ini = desde
    while ini <= hasta:
        fin = min(dt.date(ini.year, 12, 31), hasta)
        rangos.append((ini, fin))
        ini = dt.date(ini.year + 1, 1, 1)
    return rangos
