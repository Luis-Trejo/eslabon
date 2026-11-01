"""Conector de OpenFIGI con servidor falso + silver `identidad_valores` con `valid_from` (sin red ni AWS). Formas tomadas de
la API real (2026-11-01, sin llave)."""

from __future__ import annotations

import datetime as dt
import io
import json

import pyarrow.parquet as pq
import pytest
from conftest import ClienteFalso, RelojFalso, json_resp, sin_dormir

from eslabon.conectores.comun.lambda_util import FallaConector
from eslabon.conectores.openfigi import conector as co
from eslabon.conectores.openfigi import handler as ho
from eslabon.silver.almacen import AlmacenLocal
from eslabon.silver.identidad import ABIERTO, ESQUEMA_IDENTIDAD, LLAVE_TABLA, transformar_identidad

LLAVE = "00000000-1111-2222-3333-444444444444"  # NO debe aparecer en nada guardado
UTC = dt.timezone.utc
UNIVERSO = {"version": "u1", "historico_desde": "2016-01-01", "diario": ["COHR", "GOOGL", "IIVI"], "minuto": []}
ENTORNO = {"ESLABON_OPENFIGI_API_KEY": LLAVE, "ESLABON_UNIVERSO": json.dumps(UNIVERSO)}


def fila(figi, comp, clase, nombre, ticker):
    return {"figi": figi, "name": nombre, "ticker": ticker, "exchCode": "US", "compositeFIGI": comp, "securityType": "Common Stock",
            "marketSector": "Equity", "shareClassFIGI": clase, "securityType2": "Common Stock", "securityDescription": ticker}


CATALOGO = {
    "COHR": [fila("BBG000BLW102", "BBG000BLW102", "BBG001S5S6N6", "COHERENT CORP", "COHR")],
    "GOOGL": [fila("BBG009S39JX6", "BBG009S39JX6", "BBG009S39JY5", "ALPHABET INC-CL A", "GOOGL")],
    "GOOG": [fila("BBG009S3NB30", "BBG009S3NB30", "BBG009S3NB21", "ALPHABET INC-CL C", "GOOG")],
}


class ServidorFigi:
    def __init__(self, catalogo):
        self.catalogo = catalogo
        self.fallar = []

    def __call__(self, url, params, encabezados):
        assert url == co.URL
        if self.fallar:
            return self.fallar.pop(0)
        if encabezados.get("X-OPENFIGI-APIKEY") != LLAVE:
            return json_resp({"error": "Invalid API key."}, 401)
        jobs = json.loads(params["_cuerpo"].decode("utf-8"))
        assert all(j["idType"] == "TICKER" and j["exchCode"] == "US" for j in jobs) and len(jobs) <= 100
        return json_resp([{"data": self.catalogo[j["idValue"]]} if j["idValue"] in self.catalogo else {"warning": "No identifier found."}
                          for j in jobs])


def correr(bronze, srv, reloj, evento=None):
    http = ClienteFalso(srv)
    return ho.ejecutar(evento or {}, None, escritor=bronze, entorno=ENTORNO, http=http, reloj=reloj, dormir=sin_dormir), http


def filas(almacen):
    t = pq.read_table(io.BytesIO(almacen.leer(LLAVE_TABLA)))
    assert t.schema.equals(ESQUEMA_IDENTIDAD)
    return t.to_pylist()


def test_una_peticion_con_llave_en_encabezado_y_control_goog(bronze):
    reloj = RelojFalso(dt.datetime(2026, 11, 2, 23, 0, tzinfo=UTC))
    r, http = correr(bronze, ServidorFigi(CATALOGO), reloj)
    assert r["completo"] and r["trabajo"] == "semana-2026-11-02" and r["peticiones_tanda"] == 1
    u, p, e = http.llamadas[0]
    assert e["X-OPENFIGI-APIKEY"] == LLAVE and e["Content-Type"] == "application/json" and LLAVE not in u
    assert all(v.isascii() for v in e.values())
    assert [j["idValue"] for j in json.loads(p["_cuerpo"])] == ["COHR", "GOOGL", "IIVI", "GOOG"]
    for k in bronze.listar("bronze/"):
        assert LLAVE.encode() not in bronze.leer(k), k
    man = [json.loads(bronze.leer(k)) for k in bronze.listar("bronze/_manifiestos/openfigi/") if k.endswith(".ok.json")]
    assert man[0]["tickers"] == ["COHR", "GOOGL", "IIVI", "GOOG"] and man[0]["controles"] == ["GOOG"]


def test_72_tickers_caben_en_un_lote_y_mas_de_100_se_parten():
    assert len(co.planear(["T" + str(i) for i in range(72)])) == 1
    lotes = co.planear(["T" + str(i) for i in range(150)])
    assert len(lotes) == 2 and len(lotes[0]["tickers"]) == 100 and lotes[1]["tickers"][-1] == "GOOG"


def test_llave_invalida_y_longitud_inesperada_fallan_sin_guardar_llave(bronze):
    entorno = {**ENTORNO, "ESLABON_OPENFIGI_API_KEY": "y" * 36}
    with pytest.raises(FallaConector):
        ho.ejecutar({}, None, escritor=bronze, entorno=entorno, http=ClienteFalso(ServidorFigi(CATALOGO)),
                    reloj=RelojFalso(dt.datetime(2026, 11, 2, 23, 0, tzinfo=UTC)), dormir=sin_dormir)
    srv = ServidorFigi(CATALOGO)
    srv.fallar = [json_resp([{"warning": LLAVE}])] * 3
    with pytest.raises(FallaConector):
        correr(bronze, srv, RelojFalso(dt.datetime(2026, 11, 3, 23, 0, tzinfo=UTC)))
    for k in bronze.listar("bronze/"):
        assert b"y" * 36 not in bronze.leer(k) and LLAVE.encode() not in bronze.leer(k)


def test_silver_valid_from_cambios_y_faltantes(bronze, tmp_path):
    almacen = AlmacenLocal(tmp_path / "s")
    reloj = RelojFalso(dt.datetime(2026, 11, 2, 23, 0, tzinfo=UTC))
    srv = ServidorFigi(CATALOGO)
    correr(bronze, srv, reloj)
    r = transformar_identidad(bronze, almacen, reloj=reloj)
    assert not r["errores"] and r["tickers_vigentes"] == 3 and r["sin_mapeo"] == ["IIVI"] and r["cambios"] == []
    f = {x["ticker"]: x for x in filas(almacen)}
    assert f["COHR"]["valid_from"] == dt.date(2026, 11, 2) and f["COHR"]["valid_to"] == ABIERTO
    assert f["GOOG"]["es_control"] and not f["GOOGL"]["es_control"]
    assert f["GOOG"]["share_class_figi"] != f["GOOGL"]["share_class_figi"]
    assert f["IIVI"]["estado"] == "sin_mapeo" and f["IIVI"]["motivo"] == "No identifier found." and f["IIVI"]["figi"] is None

    # Semana 2: nada cambia -> solo avanza ultimo_visto, sin filas nuevas.
    reloj.t = dt.datetime(2026, 11, 9, 23, 0, tzinfo=UTC)
    correr(bronze, srv, reloj)
    transformar_identidad(bronze, almacen, reloj=reloj)
    f2 = filas(almacen)
    assert len(f2) == 4 and {x["ticker"]: x for x in f2}["COHR"]["ultimo_visto"] == dt.date(2026, 11, 9)

    # Semana 3: al ticker COHR le cambia el FIGI (otra empresa toma el ticker): se detecta, se cierra lo anterior.
    srv.catalogo = {**CATALOGO, "COHR": [fila("BBGNUEVO0001", "BBGNUEVO0001", "BBGNUEVACLS1", "OTRA EMPRESA", "COHR")]}
    reloj.t = dt.datetime(2026, 11, 16, 23, 0, tzinfo=UTC)
    correr(bronze, srv, reloj)
    r3 = transformar_identidad(bronze, almacen, reloj=reloj)
    assert [c["ticker"] for c in r3["cambios"]] == ["COHR"] and r3["cambios"][0]["dura"]
    coh = sorted((x for x in filas(almacen) if x["ticker"] == "COHR"), key=lambda x: x["valid_from"])
    assert [(str(x["valid_from"]), str(x["valid_to"]), x["figi"]) for x in coh] == [
        ("2026-11-02", "2026-11-15", "BBG000BLW102"), ("2026-11-16", "9999-12-31", "BBGNUEVO0001")]

    # Semana 4: solo cambia el nombre: nueva vigencia, pero no es cambio "duro".
    srv.catalogo = {**CATALOGO, "GOOGL": [fila("BBG009S39JX6", "BBG009S39JX6", "BBG009S39JY5", "ALPHABET-A", "GOOGL")],
                    "COHR": srv.catalogo["COHR"]}
    reloj.t = dt.datetime(2026, 11, 23, 23, 0, tzinfo=UTC)
    correr(bronze, srv, reloj)
    r4 = transformar_identidad(bronze, almacen, reloj=reloj)
    assert [(c["ticker"], c["dura"]) for c in r4["cambios"]] == [("GOOGL", False)]

    # Idempotente (reprocesa la última foto) y reconstruible desde bronze.
    esperado = sorted((x["ticker"], str(x["valid_from"]), str(x["valid_to"])) for x in filas(almacen))
    transformar_identidad(bronze, almacen, reloj=reloj)
    assert sorted((x["ticker"], str(x["valid_from"]), str(x["valid_to"])) for x in filas(almacen)) == esperado
    transformar_identidad(bronze, almacen, reloj=reloj, reconstruir=True)
    assert sorted((x["ticker"], str(x["valid_from"]), str(x["valid_to"])) for x in filas(almacen)) == esperado
