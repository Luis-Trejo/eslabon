"""Calendario de sesiones XNYS (NYSE) con `exchange_calendars` (Apache-2.0; catálogo XCAL, P0).

En Lambda viaja en la capa `eslabon-silver-deps` (sin pandas/numpy: esos vienen en la capa administrada AWS SDK for
pandas). Ojo (catálogo): NYSE anunció horario 23/5 desde el 6-dic-2026; vigilar cómo lo modela la librería.
"""

from __future__ import annotations

import datetime as dt
from typing import Protocol


class Calendario(Protocol):
    def sesiones(self, inicio: dt.date, fin: dt.date) -> set[dt.date]: ...


class CalendarioXNYS:
    def __init__(self, inicio: str = "1990-01-01"):
        import exchange_calendars as xc  # perezoso: pesado y solo lo necesita silver

        self._cal = xc.get_calendar("XNYS", start=inicio)
        self.primera = self._cal.first_session.date()
        self.ultima = self._cal.last_session.date()

    def sesiones(self, inicio: dt.date, fin: dt.date) -> set[dt.date]:
        ini, fin = max(inicio, self.primera), min(fin, self.ultima)
        if fin < ini:
            return set()
        return {s.date() for s in self._cal.sessions_in_range(ini.isoformat(), fin.isoformat())}


class CalendarioFijo:
    """Para pruebas: sesiones dadas explícitamente."""

    def __init__(self, sesiones: set[dt.date]):
        self._s = set(sesiones)

    def sesiones(self, inicio, fin):
        return {d for d in self._s if inicio <= d <= fin}
