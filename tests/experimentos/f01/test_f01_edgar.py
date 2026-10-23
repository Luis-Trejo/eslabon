"""Cliente EDGAR: ritmo <= 2/s, reintentos ante 429/403, caché, UA exacto y hora del encabezado (sin red)."""

import datetime as dt
import json

import pytest

from eslabon.experimentos.f01.descarga import Bloqueado, RespuestaHTTP
from eslabon.experimentos.f01.edgar import (URL_SUBMISSIONS, ClienteEdgar, aceptacion_desde_encabezado,
                                            cargar_config, listar_6k)
from eslabon.experimentos.f01.t0 import TZ_NY

UA = "Eslabon investigacion personal contacto@example.com"


class Reloj:
    def __init__(self):
        self.t = 0.0
        self.esperas = []

    def ahora(self):
        return self.t

    def dormir(self, s):
        self.esperas.append(s)
        self.t += s


def _cliente(tmp_path, respuestas):
    reloj, llamadas = Reloj(), []

    def get(url, ua):
        llamadas.append((url, ua))
        r = respuestas[url]
        return r.pop(0) if isinstance(r, list) else r

    c = ClienteEdgar(tmp_path, UA, 5, get=get, dormir=reloj.dormir, reloj=reloj.ahora)
    return c, llamadas, reloj


def test_ritmo_maximo_2_por_segundo_y_cache(tmp_path):
    r = {f"https://x/{i}": RespuestaHTTP(200, b"ok") for i in range(3)}
    c, llamadas, reloj = _cliente(tmp_path, r)
    assert c.peticiones_por_segundo == 2.0  # aunque se pidan 5
    for i in range(3):
        c.bajar(f"https://x/{i}")
    c.bajar("https://x/0")  # caché
    assert len(llamadas) == 3 and all(ua == UA for _, ua in llamadas)
    assert reloj.esperas == [0.5, 0.5]


def test_reintenta_429_y_luego_sigue(tmp_path):
    r = {"https://x/a": [RespuestaHTTP(429, b""), RespuestaHTTP(200, b"ok")]}
    c, llamadas, reloj = _cliente(tmp_path, r)
    assert c.bajar("https://x/a") == b"ok"
    assert 10 in reloj.esperas and len(llamadas) == 2


def test_503_reintenta_y_no_es_bloqueo(tmp_path):
    r = {"https://x/a": [RespuestaHTTP(503, b""), RespuestaHTTP(200, b"ok")],
         "https://x/b": [RespuestaHTTP(503, b"")] * 4}
    c, _, _ = _cliente(tmp_path, r)
    assert c.bajar("https://x/a") == b"ok"
    with pytest.raises(FileNotFoundError):
        c.bajar("https://x/b")


def test_bloqueo_persistente_detiene(tmp_path):
    r = {"https://x/a": [RespuestaHTTP(403, b"")] * 4}
    c, llamadas, _ = _cliente(tmp_path, r)
    with pytest.raises(Bloqueado):
        c.bajar("https://x/a")
    assert len(llamadas) == 4
    assert "bloqueo" in (tmp_path / "manifiesto.jsonl").read_text(encoding="utf-8")


def test_encabezado_es_hora_del_este():
    # encabezado real de 0001046179-26-000680 (el JSON de submissions dice 2026-10-08T14:12:39.000Z)
    a = aceptacion_desde_encabezado(b"<SEC-HEADER>x\n<ACCEPTANCE-DATETIME>20261008061239\n<TYPE>6-K\n")
    assert a == dt.datetime(2026, 10, 8, 6, 12, 39, tzinfo=TZ_NY)
    assert a.utcoffset() == dt.timedelta(hours=-4)


def test_listar_6k_filtra_forma_y_fechas(tmp_path):
    bloque = {"accessionNumber": ["a1", "a2", "a3", "a4"], "form": ["6-K", "4", "6-K/A", "6-K"],
              "filingDate": ["2026-10-08", "2026-10-08", "2016-01-08", "2014-01-01"],
              "acceptanceDateTime": ["2026-10-08T14:12:39.000Z"] * 4, "primaryDocument": ["p"] * 4,
              "size": [1, 2, 3, 4]}
    sub = {"filings": {"recent": bloque, "files": [{"name": "viejo.json", "filingTo": "2014-05-21"}]}}
    c, llamadas, _ = _cliente(tmp_path, {URL_SUBMISSIONS: RespuestaHTTP(200, json.dumps(sub).encode())})
    fs = listar_6k(c)
    assert [f.accession for f in fs] == ["a3", "a1"]
    assert len(llamadas) == 1  # no baja el archivo viejo (anterior al rango)
    assert fs[1].url_encabezado.endswith("/a1/a1.hdr.sgml")


def test_config_exige_correo(tmp_path):
    p = tmp_path / "sec.json"
    p.write_text(json.dumps({"user_agent": "sin correo"}), encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_config(p)
