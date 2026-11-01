"""Piezas falsas compartidas por las pruebas de conectores y silver (sin red ni AWS)."""

from __future__ import annotations

import datetime as dt
import json
from collections import defaultdict

import pytest

from eslabon.conectores.comun.http import Respuesta
from eslabon.escritores import EscritorLocal


class RelojFalso:
    """Avanza `paso` segundos en cada lectura (así cada observación tiene su propio sello)."""

    def __init__(self, inicio: dt.datetime, paso: float = 1.0):
        self.t, self.paso = inicio, dt.timedelta(seconds=paso)

    def __call__(self) -> dt.datetime:
        actual = self.t
        self.t += self.paso
        return actual

    def avanzar(self, **kw):
        self.t += dt.timedelta(**kw)


class ClienteFalso:
    """Cliente HTTP falso: `responder(url, params, encabezados) -> Respuesta`. Guarda todas las llamadas."""

    def __init__(self, responder):
        self.responder = responder
        self.llamadas: list[tuple[str, dict, dict]] = []

    def get(self, url, params, encabezados):
        self.llamadas.append((url, dict(params or {}), dict(encabezados)))
        return self.responder(url, dict(params or {}), dict(encabezados))

    def post(self, url, cuerpo, encabezados):
        self.llamadas.append((url, {"_cuerpo": cuerpo}, dict(encabezados)))
        return self.responder(url, {"_cuerpo": cuerpo}, dict(encabezados))


def json_resp(obj, status: int = 200, encabezados=None) -> Respuesta:
    return Respuesta(status, json.dumps(obj).encode("utf-8"), encabezados or {})


class ServidorAlpaca:
    """Simula /v2/stocks/bars y /v1/corporate-actions con paginación propia de `por_pagina` filas."""

    def __init__(self, barras: dict[str, list[dict]], acciones: dict | None = None, por_pagina: int = 3,
                 barras_min: dict[str, list[dict]] | None = None):
        self.barras, self.barras_min = barras, barras_min or {}
        self.acciones = acciones or {}
        self.por_pagina = por_pagina
        self.fallar: list[Respuesta] = []  # respuestas forzadas (se consumen primero)

    def __call__(self, url, params, encabezados):
        if self.fallar:
            return self.fallar.pop(0)
        assert encabezados.get("APCA-API-KEY-ID") and encabezados.get("APCA-API-SECRET-KEY")
        offset = int(params.get("page_token", "0"))
        if url.endswith("/v2/stocks/bars"):
            assert params["adjustment"] == "raw"
            fuente = self.barras if params["timeframe"] == "1Day" else self.barras_min
            ini, fin = params["start"], params["end"]
            planas = [(s, b) for s in params["symbols"].split(",") for b in fuente.get(s, [])
                      if ini <= b["t"] <= fin]
            pagina = planas[offset:offset + self.por_pagina]
            agrupado = defaultdict(list)
            for s, b in pagina:
                agrupado[s].append(b)
            siguiente = str(offset + self.por_pagina) if offset + self.por_pagina < len(planas) else None
            return json_resp({"bars": dict(agrupado), "next_page_token": siguiente})
        if url.endswith("/v1/corporate-actions"):
            simbolos = set(params["symbols"].split(","))
            planas = [(g, a) for g, lista in self.acciones.items() for a in lista
                      if a.get("symbol") in simbolos and params["start"] <= a["ex_date"] <= params["end"]]
            pagina = planas[offset:offset + self.por_pagina]
            agrupado = defaultdict(list)
            for g, a in pagina:
                agrupado[g].append(a)
            siguiente = str(offset + self.por_pagina) if offset + self.por_pagina < len(planas) else None
            return json_resp({"corporate_actions": dict(agrupado), "next_page_token": siguiente})
        return json_resp({"message": "not found"}, 404)


def barra_alpaca(fecha: str, c: float, v: int = 1000, hora_utc: str = "05:00:00") -> dict:
    return {"t": f"{fecha}T{hora_utc}Z", "o": c, "h": c * 1.01, "l": c * 0.99, "c": c, "v": v, "n": 10, "vw": c}


class ServidorTiingo:
    def __init__(self, precios: dict[str, list[dict]]):
        self.precios = precios
        self.fallar: list[Respuesta] = []

    def __call__(self, url, params, encabezados):
        if self.fallar:
            return self.fallar.pop(0)
        assert encabezados["Authorization"].startswith("Token ")
        ticker = url.rstrip("/").split("/")[-2].upper()
        if ticker not in self.precios:
            return json_resp({"detail": f"Error: Ticker '{ticker}' not found"}, 404)
        filas = [r for r in self.precios[ticker] if params["startDate"] <= r["date"][:10] <= params["endDate"]]
        return json_resp(filas)


def fila_tiingo(fecha: str, c: float, div: float = 0.0, split: float = 1.0) -> dict:
    return {"date": f"{fecha}T00:00:00.000Z", "open": c, "high": c * 1.01, "low": c * 0.99, "close": c,
            "volume": 5000, "adjOpen": c, "adjHigh": c, "adjLow": c, "adjClose": c, "adjVolume": 5000,
            "divCash": div, "splitFactor": split}


@pytest.fixture
def bronze(tmp_path):
    return EscritorLocal(tmp_path / "bronze")


@pytest.fixture
def reloj():
    return RelojFalso(dt.datetime(2026, 10, 22, 23, 0, tzinfo=dt.timezone.utc))


def sin_dormir(_s):
    return None
