"""Conector de Tiingo con servidor falso: cuota por hora/día/símbolos persistida, tandas y reanudación."""

from __future__ import annotations

import datetime as dt
import gzip
import json

import pytest
from conftest import ClienteFalso, RelojFalso, ServidorTiingo, fila_tiingo, json_resp, sin_dormir

from eslabon.conectores.comun import universo as uni
from eslabon.conectores.comun.lambda_util import FallaConector
from eslabon.conectores.tiingo import conector as ct
from eslabon.conectores.tiingo import handler as ht

TOKEN = "tok-NO-DEBE-APARECER"
TICKERS = tuple(f"T{i:02d}" for i in range(60))
U = uni.Universo("t1", "2016-01-01", TICKERS, ())
ENTORNO = {"ESLABON_UNIVERSO": uni.compacto(U), "ESLABON_TIINGO_TOKEN": TOKEN}


def servidor():
    return ServidorTiingo({t: [fila_tiingo("2026-10-21", 10.0), fila_tiingo("2026-10-22", 11.0, div=0.1)]
                           for t in TICKERS})


def correr(bronze, http, reloj, evento=None):
    return ht.ejecutar(evento or {}, None, escritor=bronze, entorno=ENTORNO, http=http, reloj=reloj,
                       dormir=sin_dormir)


def test_tandas_respetan_45_por_hora_y_reanudan(bronze, reloj):
    http = ClienteFalso(servidor())
    r1 = correr(bronze, http, reloj)
    assert r1["detenido_por"] == "cuota" and r1["peticiones_tanda"] == ct.LIMITE_HORA and not r1["completo"]
    # Otra invocación en la misma hora (p. ej. a mano): no gasta nada.
    reloj.avanzar(minutes=10)
    r = correr(bronze, http, reloj)
    assert r["peticiones_tanda"] == 0 and len(http.llamadas) == 45
    # Una hora después sigue con los que faltan.
    reloj.avanzar(minutes=55)
    r2 = correr(bronze, http, reloj)
    assert r2["completo"] and r2["peticiones_tanda"] == 15 and len(http.llamadas) == 60
    assert len({u for u, _, _ in http.llamadas}) == 60  # ningún ticker se pidió dos veces
    # Nada guardado contiene el token.
    for k in bronze.listar("bronze/"):
        assert TOKEN.encode() not in bronze.leer(k)


def test_ventana_deslizante_de_una_hora_entre_invocaciones(bronze):
    reloj = RelojFalso(dt.datetime(2026, 10, 22, 22, 40, tzinfo=dt.timezone.utc), paso=0.0)
    cuota = ct.CuotaTiingo(bronze, reloj)
    for i in range(45):
        assert cuota.disponible(f"X{i}")
        cuota.registrar(f"X{i}")
    assert not cuota.disponible("X0")
    cuota.guardar()
    reloj.avanzar(minutes=59)
    assert not ct.CuotaTiingo(bronze, reloj).disponible("X0")  # se lee de bronze: sigue llena
    reloj.avanzar(minutes=1, seconds=1)
    assert ct.CuotaTiingo(bronze, reloj).disponible("X0")


def test_tope_diario_y_de_simbolos_por_mes(bronze):
    reloj = RelojFalso(dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc), paso=0.0)
    cuota = ct.CuotaTiingo(bronze, reloj, limite_hora=1000, limite_dia=5, limite_simbolos_mes=3)
    for t in ("A", "B", "C"):
        cuota.registrar(t)
    assert not cuota.disponible("D")  # 4.º símbolo del mes
    assert cuota.disponible("A")  # repetir un símbolo ya usado no cuenta
    cuota.registrar("A")
    cuota.registrar("B")
    assert not cuota.disponible("A")  # 5 en 24 h
    reloj.avanzar(days=31)
    assert cuota.disponible("D")  # mes y día nuevos


def test_crudo_intacto_y_404_fallido(bronze, reloj):
    srv = servidor()
    srv.precios.pop("T03")
    with pytest.raises(FallaConector):
        correr(bronze, ClienteFalso(srv), reloj, {"simbolos": ["T01", "T03"]})
    mans = [json.loads(bronze.leer(k)) for k in bronze.listar("bronze/_manifiestos/tiingo/")]
    ok = [m for m in mans if not m["error"]]
    err = [m for m in mans if m["error"]]
    assert len(ok) == 1 and len(err) == 1 and err[0]["http_status"] == 404
    crudo = gzip.decompress(bronze.leer(ok[0]["archivo"]))
    assert json.loads(crudo) == [fila_tiingo("2026-10-21", 10.0), fila_tiingo("2026-10-22", 11.0, div=0.1)]
    assert ok[0]["solicitud"]["params"] == {"startDate": "2026-10-12", "endDate": "2026-10-22", "format": "json"}
    assert "Authorization" not in json.dumps(ok[0])


def test_aviso_de_limite_detiene_la_tanda(bronze, reloj):
    srv = servidor()
    srv.fallar = [json_resp({"detail": "You have run over your hourly request allocation."})]
    r = correr(bronze, ClienteFalso(srv), reloj, {"simbolos": ["T01", "T02"]})
    assert r["detenido_por"] == "limitado_429" and r["pendientes"] == 2


def test_historico_pre2016_reemplaza_historico_desde_y_comparte_cuota(bronze, reloj):
    """Carga antes de 2016: `desde`/`hasta` del evento mandan sobre `historico_desde` del universo y la cuota
    guardada en bronze se respeta (si el diario ya gastó 30 en la hora, la tanda solo hace 15)."""
    correr(bronze, ClienteFalso(servidor()), reloj, {"simbolos": [f"T{i:02d}" for i in range(30)]})
    http = ClienteFalso(servidor())
    evento = {"modo": "historico", "desde": "2000-01-01", "hasta": "2016-01-29"}
    reloj.avanzar(minutes=5)
    r1 = correr(bronze, http, reloj, evento)
    assert r1["trabajo"] == "historico-2000-01-01-t1-2016-01-29"
    assert r1["peticiones_tanda"] == 15 and r1["detenido_por"] == "cuota"
    assert {(p["startDate"], p["endDate"]) for _, p, _ in http.llamadas} == {("2000-01-01", "2016-01-29")}
    reloj.avanzar(minutes=61)
    r2 = correr(bronze, http, reloj, evento)
    assert r2["peticiones_tanda"] == 45 and r2["completo"]  # 60 tickers = 15 + 45
    assert len(http.llamadas) == 60 and len({u for u, _, _ in http.llamadas}) == 60


def test_trabajo_completo_no_pide_credenciales(bronze, reloj):
    correr(bronze, ClienteFalso(servidor()), reloj, {"simbolos": ["T01"]})
    r = ht.ejecutar({"simbolos": ["T01"]}, None, escritor=bronze, entorno={"ESLABON_UNIVERSO": uni.compacto(U)},
                    http=ClienteFalso(servidor()), reloj=reloj)
    assert r["completo"] and r["peticiones_tanda"] == 0
