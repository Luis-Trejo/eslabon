"""Piezas comunes: límites de tasa, reintentos, credenciales, universo y eventos."""

from __future__ import annotations

import datetime as dt
import json

import pytest
from conftest import ClienteFalso, json_resp

from eslabon.conectores.comun import credenciales as cr
from eslabon.conectores.comun import evento as ev
from eslabon.conectores.comun import universo as uni
from eslabon.conectores.comun.http import ErrorHTTP, LimitadorTasa, Respuesta, SinTiempo, pedir


class Tiempo:
    def __init__(self):
        self.t = 0.0
        self.dormido = []

    def reloj(self):
        return self.t

    def dormir(self, s):
        self.dormido.append(s)
        self.t += s


# ------------------------------------------------------------------ límites y reintentos

def test_limitador_no_pasa_de_n_por_ventana():
    t = Tiempo()
    lim = LimitadorTasa(3, 60.0, reloj=t.reloj, dormir=t.dormir)
    marcas = []
    for _ in range(7):
        lim.esperar_turno()
        marcas.append(t.t)
    for i in range(len(marcas)):
        en_ventana = [m for m in marcas if marcas[i] <= m < marcas[i] + 60.0]
        assert len(en_ventana) <= 3
    assert marcas[3] >= 60.0 and marcas[6] >= 120.0


def test_reintenta_429_respetando_retry_after_y_5xx():
    respuestas = [json_resp({}, 429, {"retry-after": "7"}), json_resp({}, 503), json_resp({"ok": 1})]
    t = Tiempo()
    c = ClienteFalso(lambda *a: respuestas.pop(0))
    r = pedir(c, "https://x", {}, {"k": "secreto"}, dormir=t.dormir, espera_base=2.0)
    assert r.status == 200 and t.dormido == [7.0, 4.0]  # Retry-After manda; luego backoff 2*2^1


def test_4xx_no_se_reintenta_y_el_error_no_lleva_encabezados():
    c = ClienteFalso(lambda *a: Respuesta(403, b'{"message":"forbidden"}'))
    with pytest.raises(ErrorHTTP) as exc:
        pedir(c, "https://x", {}, {"APCA-API-SECRET-KEY": "super-secreto"}, dormir=lambda s: None)
    assert exc.value.status == 403 and len(c.llamadas) == 1
    assert "super-secreto" not in str(exc.value) and "super-secreto" not in repr(exc.value.__dict__)


def test_sin_tiempo_no_empieza_peticion():
    c = ClienteFalso(lambda *a: json_resp({}))
    with pytest.raises(SinTiempo):
        pedir(c, "https://x", {}, {}, tiempo_restante=lambda: 5.0)
    assert c.llamadas == []


# ------------------------------------------------------------------ credenciales

def test_credenciales_entorno_con_alias_y_prioridad():
    s = cr.obtener(cr.ALPACA, "alpaca", entorno={"APCA_API_KEY_ID": "a", "ESLABON_ALPACA_SECRET": "b",
                                                 "APCA_API_SECRET_KEY": "c"})
    assert s == {"key_id": "a", "secret": "b"} and "b" not in repr(s) and "***" in repr(s)


def test_credenciales_faltantes_dicen_nombres_no_valores():
    with pytest.raises(cr.SinCredenciales) as exc:
        cr.obtener(cr.ALPACA, "alpaca", entorno={"ESLABON_ALPACA_KEY_ID": "valor-secreto"})
    assert "ESLABON_ALPACA_SECRET" in str(exc.value) and "valor-secreto" not in str(exc.value)


class SSMFalso:
    def __init__(self, valores):
        self.valores, self.pedidos = valores, []

    def get_parameters(self, Names, WithDecryption):
        assert WithDecryption is True
        self.pedidos.append(list(Names))
        return {"Parameters": [{"Name": n, "Value": self.valores[n]} for n in Names if n in self.valores]}


def test_credenciales_desde_ssm_con_prefijo():
    ssm = SSMFalso({"/eslabon/lab/tiingo/token": "tok"})
    s = cr.obtener(cr.TIINGO, "tiingo", entorno={"ESLABON_SSM_PREFIJO": "/eslabon/lab", "TIINGO_API_KEY": "otro"},
                   cliente_ssm=ssm)
    assert s["token"] == "tok" and ssm.pedidos == [["/eslabon/lab/tiingo/token"]]
    with pytest.raises(cr.SinCredenciales, match="/eslabon/lab/alpaca/secret"):
        cr.obtener(cr.ALPACA, "alpaca", entorno={"ESLABON_SSM_PREFIJO": "/eslabon/lab"},
                   cliente_ssm=SSMFalso({"/eslabon/lab/alpaca/key_id": "x"}))


# ------------------------------------------------------------------ universo y evento

def test_universo_versionado_tiene_advertencia_de_sesgo_y_cabe_en_variable():
    datos = json.loads(uni.RUTA_POR_DEFECTO.read_text(encoding="utf-8"))
    assert any("SESGO DE SELECCIÓN" in a and "D-019" in a for a in datos["advertencias"])
    u = uni.cargar(entorno={})
    assert 60 <= len(u.diario) <= 120 and set(u.minuto) == {"SPY", "QQQ"}
    assert len(set(u.diario)) == len(u.diario)
    assert len(uni.compacto(u)) < 3500  # límite de 4 KB de variables de Lambda
    assert uni.cargar(entorno={"ESLABON_UNIVERSO": uni.compacto(u)}) == u


def test_evento_ids_estables():
    u = uni.Universo("v1", "2016-01-01", ("SPY", "QQQ"), ("SPY",))
    ahora = dt.datetime(2026, 10, 22, 23, 0, tzinfo=dt.timezone.utc)  # 19:00 ET
    p = ev.interpretar({}, u, ahora, ("a", "b"))
    assert p.trabajo == "diario-2026-10-22" and p.desde == p.hasta == dt.date(2026, 10, 22)
    h = ev.interpretar({"modo": "historico"}, u, ahora, ("a", "b"))
    assert h.trabajo == "historico-2016-01-01-v1" and h.hasta == dt.date(2026, 10, 21)
    # Al día siguiente el id no cambia: se reanuda el mismo trabajo.
    assert ev.interpretar({"modo": "historico"}, u, ahora + dt.timedelta(days=1), ("a", "b")).trabajo == h.trabajo
    assert ev.interpretar({"modo": "historico", "datasets": ["b"]}, u, ahora, ("a", "b")).trabajo.endswith("-b")
    with pytest.raises(ValueError):
        ev.interpretar({"modo": "raro"}, u, ahora, ("a",))
    with pytest.raises(ValueError):
        ev.interpretar({"trabajo": "../x"}, u, ahora, ("a",))
