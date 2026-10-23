"""Conector de Alpaca con servidor falso: paginación, crudo intacto, manifiestos, idempotencia y reanudación."""

from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json

import pytest
from conftest import ClienteFalso, RelojFalso, ServidorAlpaca, barra_alpaca, json_resp, sin_dormir

from eslabon.conectores.alpaca import conector as ca
from eslabon.conectores.alpaca import handler as ha
from eslabon.conectores.comun import universo as uni
from eslabon.conectores.comun.lambda_util import FallaConector

SECRETO = "sec-NO-DEBE-APARECER"
U = uni.Universo("t1", "2026-10-01", ("SPY", "QQQ", "NVDA"), ("SPY",))
ENTORNO = {"ESLABON_UNIVERSO": uni.compacto(U), "ESLABON_ALPACA_KEY_ID": "id-NO-DEBE-APARECER",
           "ESLABON_ALPACA_SECRET": SECRETO}
DIAS = ["2026-10-13", "2026-10-14", "2026-10-15", "2026-10-16", "2026-10-19", "2026-10-20", "2026-10-21",
        "2026-10-22"]


def servidor(por_pagina=3):
    barras = {s: [barra_alpaca(d, 100 + i, hora_utc="04:00:00") for i, d in enumerate(DIAS)] for s in ("SPY", "QQQ", "NVDA")}
    minutos = {"SPY": [{"t": "2026-10-22T13:30:00Z", "o": 1, "h": 1, "l": 1, "c": 1, "v": 1, "n": 1, "vw": 1},
                       {"t": "2026-10-22T19:59:00Z", "o": 2, "h": 2, "l": 2, "c": 2, "v": 2, "n": 1, "vw": 2}]}
    acciones = {"forward_splits": [{"id": "a1", "symbol": "NVDA", "new_rate": 10, "old_rate": 1,
                                    "ex_date": "2026-10-15", "process_date": "2026-10-15"}],
                "cash_dividends": [{"id": "d1", "symbol": "SPY", "rate": 1.75, "ex_date": "2026-10-16",
                                    "record_date": "2026-10-16", "payable_date": "2026-10-31"}]}
    return ServidorAlpaca(barras, acciones, por_pagina=por_pagina, barras_min=minutos)


def correr(bronze, http, reloj, evento=None, contexto=None):
    return ha.ejecutar(evento or {}, contexto, escritor=bronze, entorno=ENTORNO, http=http, reloj=reloj,
                       dormir=sin_dormir)


def datos(bronze):
    return [k for k in bronze.listar("bronze/alpaca/")]


def manifiestos(bronze):
    return [json.loads(bronze.leer(k)) for k in bronze.listar("bronze/_manifiestos/alpaca/")]


def test_diario_pagina_guarda_crudo_intacto_y_manifiestos(bronze, reloj):
    srv = servidor()
    http = ClienteFalso(srv)
    r = correr(bronze, http, reloj)
    assert r["completo"] and r["trabajo"] == "diario-2026-10-22" and not r["fallidos"]
    # 3 símbolos x 8 días = 24 barras / 3 por página = 8 páginas; 1Min SPY: 1; acciones: 1
    assert len(http.llamadas) == 10
    mans = manifiestos(bronze)
    assert len(mans) == 10 and all(m["error"] is None for m in mans)
    for m in mans:
        crudo = gzip.decompress(bronze.leer(m["archivo"]))
        assert hashlib.sha256(crudo).hexdigest() == m["sha256"]
        assert "APCA" not in json.dumps(m["solicitud"]) and m["solicitud"]["url"].startswith(ca.HOST_DATOS)
        assert m["trabajo"] == "diario-2026-10-22" and m["ingested_at"].endswith("Z")
    assert sum(m["filas"] for m in mans if m["dataset"] == "barras_1d") == 24
    # Cadena de páginas: cada página apunta a la anterior.
    pags = [m for m in mans if m["dataset"] == "barras_1d"]
    assert pags[0]["pagina_de"] is None and pags[1]["pagina_de"] == pags[0]["siguiente_pagina"]
    # Ningún archivo guardado tiene las llaves.
    for k in bronze.listar("bronze/"):
        assert SECRETO.encode() not in bronze.leer(k) and b"id-NO-DEBE-APARECER" not in bronze.leer(k)


def test_parametros_crudos_feed_y_recorte_sip(bronze, reloj):
    http = ClienteFalso(servidor())
    correr(bronze, http, reloj, {"datasets": ["barras_1min"]})
    url, p, _ = http.llamadas[0]
    assert p["adjustment"] == "raw" and p["feed"] == "sip" and p["timeframe"] == "1Min"
    assert p["start"] == "2026-10-22T04:00:00Z"
    fin = dt.datetime.fromisoformat(p["end"].replace("Z", "+00:00"))
    assert fin <= dt.datetime(2026, 10, 22, 22, 45, tzinfo=dt.timezone.utc)  # ahora (23:00Z + segundos del reloj falso) - 16 min
    http2 = ClienteFalso(servidor())
    ha.ejecutar({"datasets": ["barras_1d"], "trabajo": "iex"}, None, escritor=bronze,
                entorno={**ENTORNO, "ESLABON_ALPACA_FEED": "iex"}, http=http2, reloj=reloj, dormir=sin_dormir)
    assert http2.llamadas[0][1]["feed"] == "iex"
    assert http2.llamadas[0][1]["end"] == "2026-10-23T03:59:59Z"  # fin del día ET (sin recorte en IEX)


def test_idempotente_mismo_trabajo_y_contenido_repetido(bronze, reloj):
    correr(bronze, ClienteFalso(servidor()), reloj)
    n_datos = len([k for k in datos(bronze) if k.endswith(".json.gz")])
    http = ClienteFalso(servidor())
    r = correr(bronze, http, reloj)  # mismo trabajo ya completo: ni una petición
    assert r["completo"] and http.llamadas == []
    r = correr(bronze, ClienteFalso(servidor()), reloj, {"trabajo": "repeticion"})  # otro trabajo, mismo contenido
    assert r["completo"]
    assert len([k for k in datos(bronze) if k.endswith(".json.gz")]) == n_datos  # no se duplicó el crudo
    rep = [m for m in manifiestos(bronze) if m["trabajo"] == "repeticion"]
    assert rep and all(m["reutilizado"] for m in rep)


def test_reanuda_desde_el_cursor_tras_429(bronze, reloj):
    srv = servidor()
    llamadas = {"n": 0}

    def responder(url, params, enc):
        llamadas["n"] += 1
        if 3 <= llamadas["n"] <= 6:  # la tercera página se topa con 429 (1 intento + 3 reintentos)
            return json_resp({"message": "too many requests"}, 429)
        return srv(url, params, enc)

    r1 = correr(bronze, ClienteFalso(responder), reloj, {"datasets": ["barras_1d"]})
    assert not r1["completo"] and r1["detenido_por"] == "limitado_429" and r1["hechos"] == 0
    http2 = ClienteFalso(srv)
    r2 = correr(bronze, http2, reloj, {"datasets": ["barras_1d"]})
    assert r2["completo"]
    assert http2.llamadas[0][1]["page_token"] == "6"  # siguió en la página 3 (offset 6), no empezó de cero
    # El resultado es el mismo que una corrida sin interrupción: 24 barras únicas.
    filas = set()
    for m in manifiestos(bronze):
        if m["dataset"] == "barras_1d" and not m["error"]:
            for s, bs in json.loads(gzip.decompress(bronze.leer(m["archivo"])))["bars"].items():
                filas |= {(s, b["t"]) for b in bs}
    assert len(filas) == 24
    errores = [m for m in manifiestos(bronze) if m["error"]]
    assert len(errores) == 1 and errores[0]["http_status"] == 429


def test_reanuda_por_tiempo_de_lambda(bronze, reloj):
    class Contexto:
        def __init__(self, ms):
            self.ms = ms

        def get_remaining_time_in_millis(self):
            self.ms -= 20_000
            return self.ms

    r1 = correr(bronze, ClienteFalso(servidor()), reloj, {"datasets": ["barras_1d"]}, Contexto(160_000))
    assert r1["detenido_por"] == "sin_tiempo" and not r1["completo"]
    r2 = correr(bronze, ClienteFalso(servidor()), reloj, {"datasets": ["barras_1d"]}, Contexto(10_000_000))
    assert r2["completo"] and r2["peticiones_total"] == 8


def test_simbolo_rechazado_queda_fallido_y_alarma_una_vez(bronze, reloj):
    def responder(url, params, enc):
        return json_resp({"message": "invalid symbol"}, 422)

    with pytest.raises(FallaConector):
        correr(bronze, ClienteFalso(responder), reloj, {"datasets": ["acciones_corporativas"]})
    r = correr(bronze, ClienteFalso(responder), reloj, {"datasets": ["acciones_corporativas"]})  # reintento
    assert r["completo"] and len(r["fallidos"]) == 1


def test_historico_planea_por_anio_para_minutos():
    items = ca.planear(U, modo="historico", desde=dt.date(2016, 1, 1), hasta=dt.date(2026, 10, 21))
    minutos = [i for i in items if i["dataset"] == "barras_1min"]
    assert len(minutos) == 11 and minutos[0]["inicio"] == "2016-01-01" and minutos[-1]["fin"] == "2026-10-21"
    assert len([i for i in items if i["dataset"] == "barras_1d"]) == 1


def test_sin_credenciales_falla_claro(bronze, reloj):
    from eslabon.conectores.comun.credenciales import SinCredenciales

    with pytest.raises(SinCredenciales):
        ha.ejecutar({}, None, escritor=bronze, entorno={"ESLABON_UNIVERSO": uni.compacto(U)},
                    http=ClienteFalso(servidor()), reloj=RelojFalso(dt.datetime(2026, 10, 22, 23, tzinfo=dt.timezone.utc)))
