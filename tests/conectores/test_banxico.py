"""Conector de Banxico con servidor falso + FIX en `macro_diaria` con la regla de publicación (sin red ni AWS)."""

from __future__ import annotations

import datetime as dt
import io
import json

import pyarrow.parquet as pq
import pytest
from conftest import ClienteFalso, RelojFalso, json_resp, sin_dormir

from eslabon.conectores.banxico import conector as cb
from eslabon.conectores.banxico import handler as hb
from eslabon.conectores.comun.lambda_util import FallaConector
from eslabon.silver.almacen import AlmacenLocal
from eslabon.silver.banxico import _siguiente_dia_semana, consolidar, transformar_banxico
from eslabon.silver.macro import ABIERTO, ESQUEMA_MACRO, llave_particion

TOKEN = "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789"  # 64 caracteres; NO debe aparecer en nada guardado
ENTORNO = {"ESLABON_BANXICO_TOKEN": TOKEN}
UTC = dt.timezone.utc
D = dt.date.fromisoformat


class ServidorBanxico:
    """SIE de mentiras: {serie: {fecha ISO: dato}}; recorta a la ventana de la URL."""

    def __init__(self, datos):
        self.datos, self.fallar = datos, []

    def __call__(self, url, params, encabezados):
        if self.fallar:
            return self.fallar.pop(0)
        if encabezados.get("Bmx-Token") != TOKEN:
            return json_resp({"error": {"mensaje": "Token invalido"}}, 401)
        assert url.startswith(cb.URL_BASE) and not params
        series, _, ini, fin = url[len(cb.URL_BASE):].split("/")
        out = []
        for s in series.split(","):
            fs = [{"fecha": f"{f[8:10]}/{f[5:7]}/{f[:4]}", "dato": v} for f, v in sorted(self.datos.get(s, {}).items()) if ini <= f <= fin]
            out.append({"idSerie": s, "titulo": "t", **({"datos": fs} if fs else {})})
        return json_resp({"bmx": {"series": out}})


FIX = {"2026-10-26": "18.5798", "2026-10-27": "18.6525", "2026-10-28": "18.6673", "2026-10-29": "N/E", "2026-10-30": "18.7962"}
PAGOS = {"2026-10-28": "18.5798"}


def correr(bronze, srv, reloj, evento=None):
    http = ClienteFalso(srv)
    return hb.ejecutar(evento or {}, None, escritor=bronze, entorno=ENTORNO, http=http, reloj=reloj, dormir=sin_dormir), http


def filas(almacen, serie="SF43718"):
    t = pq.read_table(io.BytesIO(almacen.leer(llave_particion(serie))))
    assert t.schema.equals(ESQUEMA_MACRO)
    return sorted((str(f["fecha"]), f["valor"], str(f["realtime_start"]), str(f["realtime_end"])) for f in t.to_pylist())


def test_ventanas_cubren_toda_la_historia_sin_huecos():
    items = cb.planear(modo="historico", fecha=dt.date(2026, 11, 1))
    assert len(items) == 8 and items[0]["ini"] == "1991-11-01" and items[-1]["fin"] == "2026-11-01"
    for a, b in zip(items, items[1:]):
        assert D(a["fin"]) + dt.timedelta(days=1) == D(b["ini"])
    with pytest.raises(ValueError):
        cb.planear(modo="otro", fecha=dt.date(2026, 1, 1))


def test_token_solo_en_el_encabezado_nunca_en_url_ni_en_bronze(bronze):
    reloj = RelojFalso(dt.datetime(2026, 10, 30, 22, 0, tzinfo=UTC))
    r, http = correr(bronze, ServidorBanxico({"SF43718": FIX}), reloj)
    assert r["completo"] and r["trabajo"] == "diario-2026-10-30"
    u, p, e = http.llamadas[0]
    assert TOKEN not in u and not p and e["Bmx-Token"] == TOKEN and e["Bmx-Token"].isascii()
    assert u.endswith("SF43718,SF60653/datos/2026-10-20/2026-10-30")
    for k in bronze.listar("bronze/"):
        assert TOKEN.encode() not in bronze.leer(k), k


def test_token_invalido_falla_y_respuesta_con_token_no_se_guarda(bronze):
    with pytest.raises(FallaConector):
        hb.ejecutar({}, None, escritor=bronze, entorno={"ESLABON_BANXICO_TOKEN": "x" * 64}, http=ClienteFalso(ServidorBanxico({})),
                    reloj=RelojFalso(dt.datetime(2026, 10, 30, 22, 0, tzinfo=UTC)), dormir=sin_dormir)
    err = [json.loads(bronze.leer(k)) for k in bronze.listar("bronze/_manifiestos/banxico/") if k.endswith(".error.json")]
    assert len(err) == 1 and err[0]["http_status"] == 401
    srv = ServidorBanxico({})
    srv.fallar = [json_resp({"bmx": {"series": [{"idSerie": TOKEN}]}})] * 3
    with pytest.raises(FallaConector):
        correr(bronze, srv, RelojFalso(dt.datetime(2026, 10, 31, 22, 0, tzinfo=UTC)))
    for k in bronze.listar("bronze/"):
        assert TOKEN.encode() not in bronze.leer(k)


def test_forma_inesperada_no_se_guarda_como_buena(bronze):
    srv = ServidorBanxico({})
    srv.fallar = [json_resp({"otra": 1})] * 3
    with pytest.raises(FallaConector):
        correr(bronze, srv, RelojFalso(dt.datetime(2026, 10, 30, 22, 0, tzinfo=UTC)))
    assert not [k for k in bronze.listar("bronze/_manifiestos/banxico/") if k.endswith(".ok.json")]


def test_regla_point_in_time_fix_se_conoce_el_dia_del_dof(bronze, tmp_path):
    almacen = AlmacenLocal(tmp_path / "s")
    reloj = RelojFalso(dt.datetime(2026, 10, 30, 22, 0, tzinfo=UTC))
    correr(bronze, ServidorBanxico({"SF43718": FIX, "SF60653": PAGOS}), reloj)
    r = transformar_banxico(bronze, almacen, reloj=reloj)
    assert not r["errores"] and r["imposibles"] == 0 and r["revisiones"] == 0
    # Cada FIX se conoce en la fecha de la SIGUIENTE fila (día hábil bancario); "N/E" no genera fila ni cuenta como hábil.
    assert filas(almacen) == [
        ("2026-10-26", 18.5798, "2026-10-27", "9999-12-31"),
        ("2026-10-27", 18.6525, "2026-10-28", "9999-12-31"),
        ("2026-10-28", 18.6673, "2026-10-30", "9999-12-31"),
        ("2026-10-30", 18.7962, "2026-11-02", "9999-12-31"),  # estimado: viernes -> lunes
    ]
    assert filas(almacen, "SF60653") == [("2026-10-28", 18.5798, "2026-10-28", "9999-12-31")]
    assert r["series"]["SF43718"]["rezago_publicacion_max_dias"] == 3
    # El lunes fue inhábil: al llegar la fila del martes se corrige la estimación (nunca se queda temprana).
    datos2 = {**FIX, "2026-11-03": "18.9000"}
    reloj.t = dt.datetime(2026, 11, 3, 22, 0, tzinfo=UTC)
    correr(bronze, ServidorBanxico({"SF43718": datos2}), reloj)
    transformar_banxico(bronze, almacen, reloj=reloj)
    assert filas(almacen)[3] == ("2026-10-30", 18.7962, "2026-11-03", "9999-12-31")
    # Idempotente y reconstruible.
    esperado = filas(almacen)
    transformar_banxico(bronze, almacen, reloj=reloj)
    assert filas(almacen) == esperado
    transformar_banxico(bronze, almacen, reloj=reloj, reconstruir=True)
    assert filas(almacen) == esperado


def test_revision_no_reescribe_el_pasado(bronze, tmp_path):
    almacen = AlmacenLocal(tmp_path / "s")
    reloj = RelojFalso(dt.datetime(2026, 10, 30, 22, 0, tzinfo=UTC))
    correr(bronze, ServidorBanxico({"SF43718": FIX}), reloj)
    transformar_banxico(bronze, almacen, reloj=reloj)
    reloj.t = dt.datetime(2026, 11, 3, 22, 0, tzinfo=UTC)
    correr(bronze, ServidorBanxico({"SF43718": {**FIX, "2026-10-27": "18.7000", "2026-11-03": "18.9"}}), reloj)
    r = transformar_banxico(bronze, almacen, reloj=reloj)
    assert r["revisiones"] == 1
    f = [x for x in filas(almacen) if x[0] == "2026-10-27"]
    assert f == [("2026-10-27", 18.6525, "2026-10-28", "2026-11-02"), ("2026-10-27", 18.7, "2026-11-03", "9999-12-31")]


def test_consolidar_correccion_antes_de_publicarse():
    prov = lambda ing: {"ingested_at": dt.datetime.fromisoformat(ing + "T22:00:00+00:00"), "sha256_origen": "s", "archivo_origen": "a"}  # noqa: E731
    obs = [{"serie": "SF43718", "fecha": D("2026-10-27"), "valor": 1.0, **prov("2026-10-27")},
           {"serie": "SF43718", "fecha": D("2026-10-27"), "valor": 2.0, **prov("2026-10-27")}]
    f, rev = consolidar("SF43718", [], obs)
    assert rev == 1 and len(f) >= 1 and all(x["realtime_start"] >= x["fecha"] for x in f)
    assert f[-1]["realtime_end"] == ABIERTO and f[-1]["valor"] == 2.0
    assert _siguiente_dia_semana(D("2026-10-30")) == D("2026-11-02")


def test_trabajo_completo_no_gasta_peticiones(bronze):
    reloj = RelojFalso(dt.datetime(2026, 10, 30, 22, 0, tzinfo=UTC))
    srv = ServidorBanxico({"SF43718": FIX})
    correr(bronze, srv, reloj)
    r, http = correr(bronze, srv, reloj)
    assert r["peticiones_tanda"] == 0 and not http.llamadas
    h, http = correr(bronze, srv, reloj, {"modo": "historico"})
    assert h["completo"] and len(http.llamadas) == 7 and h["trabajo"] == "historico-1991-11-01"  # hasta 2026-10-30
