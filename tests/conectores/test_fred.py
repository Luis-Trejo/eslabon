"""Conector de FRED/ALFRED con servidor falso + silver `macro_diaria` point-in-time (sin red ni AWS)."""

from __future__ import annotations

import datetime as dt
import io
import json

import pyarrow.parquet as pq
import pytest
from conftest import ClienteFalso, RelojFalso, json_resp, sin_dormir

from eslabon.conectores.comun.lambda_util import FallaConector
from eslabon.conectores.fred import conector as cf
from eslabon.conectores.fred import handler as hf
from eslabon.silver import handler as hs
from eslabon.silver.almacen import AlmacenLocal
from eslabon.silver.macro import (ABIERTO, ESQUEMA_MACRO, llave_particion, pintar, tramos_de_observacion,
                                  transformar_macro)

LLAVE = "abcdef0123456789abcdef0123456789"  # 32 caracteres, como una llave real; NO debe aparecer en nada guardado
ENTORNO = {"ESLABON_FRED_API_KEY": LLAVE, "ESLABON_FRED_SERIES": json.dumps({"version": "f1", "series": ["DGS10"]})}
D = dt.date.fromisoformat


class ServidorFred:
    """ALFRED de mentiras: `historia[serie]` = [(fecha, valor, realtime_start, realtime_end)], recorta a la ventana
    pedida como lo hace FRED y pagina con limit/offset."""

    def __init__(self, historia: dict[str, list[tuple]], vintages: dict[str, list[str]]):
        self.historia, self.vintages = historia, vintages
        self.fallar: list = []

    def __call__(self, url, params, encabezados):
        if self.fallar:
            return self.fallar.pop(0)
        if params.get("api_key") != LLAVE:
            return json_resp({"error_code": 400, "error_message": f"Bad Request. The value {params.get('api_key')} "
                                                                  "for variable api_key is not registered."}, 400)
        serie = params["series_id"]
        if serie not in self.historia:
            return json_resp({"error_code": 400, "error_message": "Bad Request. The series does not exist."}, 400)
        limit, offset = int(params["limit"]), int(params["offset"])
        if url == cf.URL_VINT:
            v = self.vintages[serie]
            return json_resp({"count": len(v), "offset": offset, "limit": limit, "vintage_dates": v[offset:offset + limit]})
        assert url == cf.URL_OBS
        a, b = params["realtime_start"], params["realtime_end"]
        ini_obs = params.get("observation_start", "1776-07-04")
        filas = [{"realtime_start": max(rs, a), "realtime_end": min(re, b), "date": f, "value": v}
                 for f, v, rs, re in sorted(self.historia[serie]) if rs <= b and re >= a and f >= ini_obs]
        return json_resp({"realtime_start": a, "realtime_end": b, "count": len(filas), "offset": offset,
                          "limit": limit, "observations": filas[offset:offset + limit]})


HISTORIA = [
    ("2020-01-01", "1.0", "2020-01-02", "2020-01-09"),
    ("2020-01-01", "1.1", "2020-01-10", "9999-12-31"),  # revisión
    ("2020-01-02", "2.0", "2020-01-03", "9999-12-31"),
    ("2020-01-03", ".", "2020-01-04", "9999-12-31"),  # sin dato
]
VINTAGES = ["2020-01-02", "2020-01-03", "2020-01-04", "2020-01-10"]


@pytest.fixture
def chico(monkeypatch):
    """Límites diminutos para ejercitar paginación y ventanas de vintages."""
    monkeypatch.setattr(cf, "VINTAGES_POR_VENTANA", 2)
    monkeypatch.setattr(cf, "LIMITE_VINTAGES", 3)
    monkeypatch.setattr(cf, "LIMITE_FILAS", 2)


def correr(bronze, srv, reloj, evento):
    return hf.ejecutar(evento, None, escritor=bronze, entorno=ENTORNO, http=ClienteFalso(srv), reloj=reloj,
                       dormir=sin_dormir)


def filas_silver(almacen, serie="DGS10"):
    t = pq.read_table(io.BytesIO(almacen.leer(llave_particion(serie))))
    assert t.schema.equals(ESQUEMA_MACRO)
    return sorted((str(f["fecha"]), f["valor"], str(f["realtime_start"]), str(f["realtime_end"]))
                  for f in t.to_pylist())


def test_historico_vintages_por_ventanas_y_sin_llave(bronze, chico):
    reloj = RelojFalso(dt.datetime(2020, 1, 11, 23, 0, tzinfo=dt.timezone.utc))
    srv = ServidorFred({"DGS10": list(HISTORIA)}, {"DGS10": list(VINTAGES)})
    http = ClienteFalso(srv)
    r = hf.ejecutar({"modo": "historico"}, None, escritor=bronze, entorno=ENTORNO, http=http, reloj=reloj,
                    dormir=sin_dormir)
    assert r["completo"] and r["trabajo"] == "historico-f1" and not r["fallidos"]
    urls = [(u.rsplit("/", 1)[-1], p.get("realtime_start"), p.get("offset")) for u, p, _ in http.llamadas]
    # 2 páginas de vintages (3 + 1) y luego 2 ventanas: [01-02, 01-03] (1 fila) y [01-04, 9999] (3 filas, 2 páginas)
    assert urls == [("vintagedates", "1776-07-04", "0"), ("vintagedates", "1776-07-04", "3"),
                    ("observations", "2020-01-02", "0"), ("observations", "2020-01-04", "0"),
                    ("observations", "2020-01-04", "2")]
    assert all(p["api_key"] == LLAVE for _, p, _ in http.llamadas)
    for k in bronze.listar("bronze/"):
        assert LLAVE.encode() not in bronze.leer(k), k
    mans = [json.loads(bronze.leer(k)) for k in bronze.listar("bronze/_manifiestos/fred/observaciones/")]
    assert all("api_key" not in m["solicitud"]["params"] for m in mans) and {m["serie"] for m in mans} == {"DGS10"}


def test_silver_reconstruye_alfred_y_suma_la_foto_diaria(bronze, tmp_path, chico):
    almacen = AlmacenLocal(tmp_path / "silver")
    srv = ServidorFred({"DGS10": list(HISTORIA)}, {"DGS10": list(VINTAGES)})
    reloj = RelojFalso(dt.datetime(2020, 1, 11, 23, 0, tzinfo=dt.timezone.utc))
    correr(bronze, srv, reloj, {"modo": "historico"})
    r = transformar_macro(bronze, almacen, reloj=reloj)
    assert not r["errores"] and r["imposibles"] == 0 and r["series_con_revisiones"] == ["DGS10"]
    # Las ventanas recortadas se vuelven a unir: silver == historia de ALFRED.
    assert filas_silver(almacen) == [
        ("2020-01-01", 1.0, "2020-01-02", "2020-01-09"),
        ("2020-01-01", 1.1, "2020-01-10", "9999-12-31"),
        ("2020-01-02", 2.0, "2020-01-03", "9999-12-31"),
        ("2020-01-03", None, "2020-01-04", "9999-12-31"),
    ]
    # Cuatro días después FRED revisa 2020-01-02 (2.0 -> 2.5 desde el 01-15) y llega la foto diaria del 01-15.
    srv.historia["DGS10"] = [h for h in HISTORIA if h[0] != "2020-01-02"] + [
        ("2020-01-02", "2.0", "2020-01-03", "2020-01-14"), ("2020-01-02", "2.5", "2020-01-15", "9999-12-31")]
    reloj.t = dt.datetime(2020, 1, 15, 23, 0, tzinfo=dt.timezone.utc)
    rd = correr(bronze, srv, reloj, {"modo": "diario"})
    assert rd["completo"] and rd["trabajo"] == "diario-2020-01-15"
    transformar_macro(bronze, almacen, reloj=reloj)
    esperado = [
        ("2020-01-01", 1.0, "2020-01-02", "2020-01-09"),
        ("2020-01-01", 1.1, "2020-01-10", "9999-12-31"),
        ("2020-01-02", 2.0, "2020-01-03", "2020-01-14"),  # lo último que sabíamos hasta la foto nueva
        ("2020-01-02", 2.5, "2020-01-15", "9999-12-31"),
        ("2020-01-03", None, "2020-01-04", "9999-12-31"),
    ]
    assert filas_silver(almacen) == esperado
    # Idempotente: otra corrida (re-procesa el día de la marca) y una reconstrucción dan lo mismo.
    transformar_macro(bronze, almacen, reloj=reloj)
    assert filas_silver(almacen) == esperado
    transformar_macro(bronze, almacen, reloj=reloj, reconstruir=True)
    assert filas_silver(almacen) == esperado


def test_pintar_abierto_se_extiende_hasta_el_siguiente_y_une_iguales():
    t = lambda rs, re, v, ing, ab: {"serie": "X", "fecha": D("2020-01-01"), "valor": v, "realtime_start": D(rs),
                                    "realtime_end": D(re), "abierto": ab, "sha256_origen": "s",
                                    "ingested_at": dt.datetime.fromisoformat(ing + "T23:00:00+00:00")}
    # Foto del viernes y del lunes con el mismo valor: el fin de semana no queda como hueco.
    r = pintar([t("2020-01-03", "2020-01-03", 5.0, "2020-01-03", True), t("2020-01-06", "2020-01-06", 5.0, "2020-01-06", True)])
    assert [(str(x["realtime_start"]), str(x["realtime_end"])) for x in r] == [("2020-01-03", "9999-12-31")]
    # Un tramo cerrado (la serie lo quitó, p. ej. el recorte a 3 años de ICE) NO se reabre.
    r = pintar([t("2020-01-02", "2020-01-20", 5.0, "2020-02-01", False)])
    assert r[0]["realtime_end"] == D("2020-01-20")


def test_llave_invalida_falla_con_cuerpo_censurado(bronze, reloj):
    srv = ServidorFred({"DGS10": list(HISTORIA)}, {"DGS10": list(VINTAGES)})
    entorno = {**ENTORNO, "ESLABON_FRED_API_KEY": "x" * 32}
    with pytest.raises(FallaConector):
        hf.ejecutar({"modo": "diario"}, None, escritor=bronze, entorno=entorno, http=ClienteFalso(srv), reloj=reloj,
                    dormir=sin_dormir)
    err = [json.loads(bronze.leer(k)) for k in bronze.listar("bronze/_manifiestos/fred/") if k.endswith(".error.json")]
    assert len(err) == 1 and err[0]["http_status"] == 400
    for k in bronze.listar("bronze/"):
        assert b"x" * 32 not in bronze.leer(k)


def test_respuesta_que_trae_la_llave_no_se_guarda(bronze, reloj):
    srv = ServidorFred({"DGS10": list(HISTORIA)}, {"DGS10": list(VINTAGES)})
    srv.fallar = [json_resp({"count": 0, "observations": [], "eco": LLAVE})] * 3
    with pytest.raises(FallaConector):
        correr(bronze, srv, reloj, {"modo": "diario"})
    for k in bronze.listar("bronze/"):
        assert LLAVE.encode() not in bronze.leer(k)


def test_429_se_reintenta_y_series_del_evento(bronze, reloj):
    srv = ServidorFred({"DGS10": list(HISTORIA), "DGS2": list(HISTORIA)}, {})
    srv.fallar = [json_resp({"error_code": 429, "error_message": "Too Many Requests"}, 429, {"retry-after": "1"})]
    r = correr(bronze, srv, reloj, {"modo": "diario", "fecha": "2020-01-15", "series": ["DGS2"]})
    assert r["completo"] and r["trabajo"] == "diario-2020-01-15-s1-DGS2" and r["peticiones_tanda"] == 1
    with pytest.raises(ValueError):
        correr(bronze, srv, reloj, {"series": ["dgs10; drop"]})


def test_silver_handler_corre_macro_y_precios(bronze, tmp_path, chico):
    srv = ServidorFred({"DGS10": list(HISTORIA)}, {"DGS10": list(VINTAGES)})
    reloj = RelojFalso(dt.datetime(2020, 1, 11, 23, 0, tzinfo=dt.timezone.utc))
    correr(bronze, srv, reloj, {"modo": "historico"})
    r = hs.ejecutar({"tablas": ["macro"]}, None, bronze=bronze, almacen=AlmacenLocal(tmp_path / "s"), reloj=reloj)
    assert r["macro"]["series"] == 1 and r["macro"]["imposibles"] == 0 and not r["errores"]


def test_series_de_config_y_ventanas():
    version, ids = cf.cargar_series({})
    assert version == "fred-v3" and ids == ["DGS2", "DGS10", "T10Y2Y", "DFII10", "DTWEXBGS", "BAMLH0A0HYM2",
                                            "BAMLC0A0CM", "VIXCLS", "DFF", "NASDAQ100", "DEXMXUS"]
    assert cf.ventanas([]) == [["1776-07-04", "9999-12-31"]]
    assert cf.ventanas(["2020-01-02", "2020-03-01"]) == [["2020-01-02", "2020-02-29"], ["2020-03-01", "9999-12-31"]]
    assert ABIERTO == dt.date(9999, 12, 31)


def test_nada_se_conoce_antes_de_su_fecha():
    """ALFRED trae VIXCLS de feriados fechado desde el día hábil anterior (L-021): se recorre a la fecha del dato."""
    crudo = json.dumps({"observations": [
        {"date": "2024-07-04", "value": "12.26", "realtime_start": "2024-07-03", "realtime_end": "9999-12-31"},
        {"date": "2024-07-05", "value": "12.48", "realtime_start": "2024-07-05", "realtime_end": "9999-12-31"},
    ]}).encode("utf-8")
    manifiesto = {"serie": "VIXCLS", "ingested_at": "2026-10-23T19:40:00Z", "sha256": "x", "archivo": "y"}
    tramos = tramos_de_observacion(manifiesto, crudo)
    assert [(t["fecha"], t["realtime_start"]) for t in tramos] == [(D("2024-07-04"), D("2024-07-04")),
                                                                  (D("2024-07-05"), D("2024-07-05"))]
    assert all(t["realtime_start"] >= t["fecha"] for t in tramos)
