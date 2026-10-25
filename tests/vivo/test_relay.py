"""Relay del modo en vivo (src/eslabon/vivo) contra un Alpaca FALSO local: seguridad (Origin, Host, token, sin
comandos), tope de 30 símbolos (405), 406, 402, envíos agrupados, cola acotada, reconexión con backoff, snapshots REST
y archivos locales. Sin red externa ni llaves reales."""

from __future__ import annotations

import asyncio
import datetime as dt
import json
from contextlib import asynccontextmanager

import pytest
from websockets.asyncio.client import connect
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed, InvalidStatus

from eslabon.vivo import config as cv
from eslabon.vivo import relay as rl
from eslabon.vivo.estado import Estado

ORIGEN = "http://127.0.0.1:5180"
CRED = {"key_id": "LLAVE-FALSA", "secret": "SECRETO-FALSO"}
T0 = "2026-10-26T14:00:00Z"  # lunes 10:00 ET (sesión regular)
UNIVERSO = tuple(f"S{i:02d}" for i in range(30)) + ("NVDA", "DIA", "SKHY")


def datos_config(stream=None, **cambios) -> dict:
    d = {"feed": "iex", "url_stream": "ws://x", "url_stream_prueba": "ws://x", "simbolo_prueba": "FAKEPACA",
         "url_snapshots": "http://x", "limite_simbolos_stream": 30, "canales": ["trades", "bars"],
         "segundos_snapshot": 60, "ms_lote": 100, "relay": {"host": "127.0.0.1", "puerto": 0, "puerto_front": 5180},
         "stream": stream if stream is not None else ["NVDA"] + [f"S{i:02d}" for i in range(29)]}
    d.update(cambios)
    return d


def cfg(**kw) -> cv.ConfigVivo:
    return cv.validar(datos_config(**kw), UNIVERSO)


class AlpacaFalso:
    """Imita el stream de datos: connected → auth → subscribe (405 si pasa del límite) → trades."""

    def __init__(self, limite=30, error_tras_auth=None, cerrar_tras_suscribir=0, trades=(), rechazar_auth=False):
        self.limite, self.error_tras_auth, self.cerrar_tras_suscribir = limite, error_tras_auth, cerrar_tras_suscribir
        self.trades, self.rechazar_auth = list(trades), rechazar_auth
        self.conexiones = 0
        self.suscripciones: list[list[str]] = []
        self.acciones: list[str] = []
        self.url = ""

    async def manejar(self, ws):
        self.conexiones += 1
        n = self.conexiones
        await ws.send(json.dumps([{"T": "success", "msg": "connected"}]))
        auth = json.loads(await ws.recv())
        self.acciones.append(auth.get("action"))
        if self.rechazar_auth or auth.get("key") != CRED["key_id"] or auth.get("secret") != CRED["secret"]:
            await ws.send(json.dumps([{"T": "error", "code": 402, "msg": "auth failed"}]))
            await ws.close()
            return
        if self.error_tras_auth:
            await ws.send(json.dumps([{"T": "error", "code": self.error_tras_auth, "msg": "connection limit exceeded"}]))
            await ws.close()
            return
        await ws.send(json.dumps([{"T": "success", "msg": "authenticated"}]))
        try:
            await self._sesion(ws, n)
        except ConnectionClosed:
            pass

    async def _sesion(self, ws, n):
        async for crudo in ws:
            m = json.loads(crudo)
            self.acciones.append(m.get("action"))
            if m.get("action") != "subscribe":
                continue
            simbolos = m.get("trades", [])
            if len(simbolos) > self.limite:
                await ws.send(json.dumps([{"T": "error", "code": 405, "msg": "symbol limit exceeded"}]))
                continue
            self.suscripciones.append(simbolos)
            await ws.send(json.dumps([{"T": "subscription", "trades": simbolos, "bars": simbolos}]))
            if n <= self.cerrar_tras_suscribir:
                await ws.close()
                return
            for s, p, t in self.trades:
                await ws.send(json.dumps([{"T": "t", "S": s, "p": p, "t": t, "s": 1, "x": "V"}]))


@asynccontextmanager
async def entorno(falso: AlpacaFalso, configuracion=None, tmp_path=None, snapshot=None, **kw):
    esperas: list[float] = []

    async def dormir(s):
        esperas.append(s)
        await asyncio.sleep(0.01)

    async with serve(falso.manejar, "127.0.0.1", 0) as srv:
        falso.url = f"ws://127.0.0.1:{srv.sockets[0].getsockname()[1]}"
        r = rl.Relay(configuracion or cfg(), CRED, url_stream=falso.url, puerto=0, dormir=dormir, rng=lambda: 1.0,
                     pedir_snapshot=snapshot or (lambda simbolos: {}), dir_vivo=tmp_path, seg_snapshot=0.05, **kw)
        listo = asyncio.Event()
        tarea = asyncio.create_task(r.correr(lambda _r: listo.set()))
        await asyncio.wait_for(listo.wait(), 5)
        r.esperas = esperas
        try:
            yield r
        finally:
            r.detener()
            await asyncio.wait_for(tarea, 5)


async def pestana(r, token=None, origen=ORIGEN):
    ws = await connect(f"ws://127.0.0.1:{r.puerto_real}/", origin=origen)
    await ws.send(json.dumps({"tipo": "hola", "token": r.token if token is None else token}))
    return ws


async def recibir_hasta(ws, cond, segundos=3.0) -> list[dict]:
    vistos, fin = [], asyncio.get_running_loop().time() + segundos
    while asyncio.get_running_loop().time() < fin:
        try:
            m = json.loads(await asyncio.wait_for(ws.recv(), fin - asyncio.get_running_loop().time()))
        except asyncio.TimeoutError:
            break
        vistos.append(m)
        if cond(m, vistos):
            break
    return vistos


def correr(coro):
    return asyncio.run(asyncio.wait_for(coro, 20))


# ---------------------------------------------------------------- configuración

def test_config_real_valida_30_simbolos_del_universo():
    c = cv.cargar()
    assert len(c.stream) == 30 and c.limite == 30 and set(c.stream) <= set(c.universo)
    assert len(c.universo) == 72 and len(c.rest) == 42
    assert c.host == "127.0.0.1" and c.origenes == {"http://127.0.0.1:5180", "http://localhost:5180",
                                                    "http://127.0.0.1:5181", "http://localhost:5181"}


@pytest.mark.parametrize("cambio, mensaje", [
    ({"stream": [f"S{i:02d}" for i in range(30)] + ["NVDA"]}, "405"),
    ({"stream": ["NVDA", "NVDA"]}, "repetidos"),
    ({"stream": ["ZZZZ"]}, "fuera del universo"),
    ({"relay": {"host": "0.0.0.0", "puerto": 1, "puerto_front": 5180}}, "127.0.0.1"),
])
def test_config_rechaza(cambio, mensaje):
    with pytest.raises(cv.ConfigInvalida, match=mensaje):
        cv.validar(datos_config(**cambio), UNIVERSO)


# ---------------------------------------------------------------- seguridad

def test_origin_invalido_rechazado_en_el_handshake():
    async def caso():
        async with entorno(AlpacaFalso()) as r:
            for malo in ("http://evil.example", "http://127.0.0.1:9999", "null"):
                with pytest.raises(InvalidStatus) as e:
                    await connect(f"ws://127.0.0.1:{r.puerto_real}/", origin=malo)
                assert e.value.response.status_code == 403
            with pytest.raises(InvalidStatus):  # sin Origin
                await connect(f"ws://127.0.0.1:{r.puerto_real}/")
            assert r.estado.clientes == 0
    correr(caso())


def test_host_invalido_rechazado_dns_rebinding():
    async def caso():
        async with entorno(AlpacaFalso()) as r:
            lector, escritor = await asyncio.open_connection("127.0.0.1", r.puerto_real)
            escritor.write((f"GET / HTTP/1.1\r\nHost: evil.example:{r.puerto_real}\r\nUpgrade: websocket\r\n"
                            f"Connection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
                            f"Sec-WebSocket-Version: 13\r\nOrigin: {ORIGEN}\r\n\r\n").encode())
            await escritor.drain()
            linea = await asyncio.wait_for(lector.readline(), 3)
            escritor.close()
            assert b" 403 " in linea
    correr(caso())


def test_token_invalido_rechazado_y_valido_recibe_datos(tmp_path):
    async def caso():
        async with entorno(AlpacaFalso(trades=[("NVDA", 180.5, T0)]), tmp_path=tmp_path) as r:
            sesion = json.loads((tmp_path / "relay.json").read_text(encoding="utf-8"))
            assert sesion["token"] == r.token and sesion["url"] == f"ws://127.0.0.1:{r.puerto_real}/"
            for malo in ("x" * 43, "", 123):
                ws = await pestana(r, token=malo)
                with pytest.raises(ConnectionClosed):
                    await asyncio.wait_for(ws.recv(), 3)
                assert ws.close_code == 4401
            ws = await pestana(r)
            hola = json.loads(await asyncio.wait_for(ws.recv(), 3))
            assert hola["tipo"] == "hola" and hola["fuente"] == "IEX" and "4 %" in hola["nota"]
            vistos = await recibir_hasta(ws, lambda m, _v: "NVDA" in m.get("precios", {}))
            nvda = vistos[-1]["precios"]["NVDA"]
            assert nvda["p"] == 180.5 and nvda["dia"] == "2026-10-26" and nvda["origen"] == "ws"
            assert vistos[-1]["meta"]["mensajes"] >= 1 and vistos[-1]["meta"]["ultimoMensaje"]
            await ws.close()
        assert not (tmp_path / "relay.json").exists()  # la sesión se borra al salir
    correr(caso())


def test_no_acepta_comandos_ni_ordenes():
    async def caso():
        falso = AlpacaFalso()
        async with entorno(falso) as r:
            ws = await pestana(r)
            await asyncio.wait_for(ws.recv(), 3)
            await ws.send(json.dumps({"tipo": "ping"}))
            assert any(m.get("tipo") == "pong" for m in await recibir_hasta(ws, lambda m, _v: m.get("tipo") == "pong"))
            await ws.send(json.dumps({"action": "order", "symbol": "NVDA", "side": "buy", "qty": 1}))
            with pytest.raises(ConnectionClosed):
                while True:
                    await asyncio.wait_for(ws.recv(), 3)
            assert ws.close_code == 4400
            await asyncio.sleep(0.1)
        assert set(falso.acciones) <= {"auth", "subscribe"}  # nada se reenvía a la fuente
    correr(caso())


def test_el_relay_no_tiene_codigo_de_ordenes():
    import inspect
    fuente = inspect.getsource(rl)
    for prohibido in ("/v2/orders", "paper-api", "api.alpaca.markets/v2", "submit_order", "place_order"):
        assert prohibido not in fuente
    assert not [m for m in dir(rl.Relay) if any(p in m.lower() for p in ("orden", "order", "buy", "sell", "compra", "vend"))]


# ---------------------------------------------------------------- límite, errores de Alpaca y reconexión

def test_405_recorta_la_lista_y_pasa_los_sobrantes_a_rest():
    async def caso():
        falso = AlpacaFalso(limite=28)
        async with entorno(falso) as r:
            for _ in range(100):
                if falso.suscripciones:
                    break
                await asyncio.sleep(0.02)
            assert [len(s) for s in falso.suscripciones] == [25]
            assert len(r.simbolos) == 25 and set(r.rest) >= {f"S{i:02d}" for i in range(24, 29)}
            assert any(e["codigo"] == 405 for e in r.estado.errores)
    correr(caso())


def test_406_no_reintenta_en_bucle_y_deja_el_stream():
    async def caso():
        falso = AlpacaFalso(error_tras_auth=406)
        async with entorno(falso) as r:
            for _ in range(200):
                if not r.estado.stream_activo:
                    break
                await asyncio.sleep(0.02)
            assert falso.conexiones == rl.MAX_406 and not r.estado.stream_activo
            assert r.esperas == [rl.ESPERA_406] * (rl.MAX_406 - 1)  # espera larga, no bucle rápido
    correr(caso())


def test_402_autenticacion_fallida_para_sin_reintentos():
    async def caso():
        falso = AlpacaFalso(rechazar_auth=True)
        async with entorno(falso) as r:
            for _ in range(100):
                if not r.estado.stream_activo:
                    break
                await asyncio.sleep(0.02)
            assert falso.conexiones == 1 and not r.estado.stream_activo and r.esperas == []
            assert any(e["codigo"] == 402 for e in r.estado.errores)
            assert all("SECRETO" not in json.dumps(e) and "LLAVE" not in json.dumps(e) for e in r.estado.errores)
    correr(caso())


def test_reconexion_con_backoff_y_resuscripcion():
    async def caso():
        falso = AlpacaFalso(cerrar_tras_suscribir=2, trades=[("NVDA", 181.0, T0)])
        async with entorno(falso) as r:
            ws = await pestana(r)
            vistos = await recibir_hasta(ws, lambda m, _v: "NVDA" in m.get("precios", {}), 5)
            assert vistos[-1]["precios"]["NVDA"]["p"] == 181.0
            assert falso.conexiones == 3 and len(falso.suscripciones) == 3  # re-suscribe en cada reconexión
            assert r.estado.reconexiones == 2 and r.esperas == [1.0, 2.0]  # backoff (rng=1 → techo)
            await ws.close()
    correr(caso())


def test_backoff_exponencial_con_jitter_y_tope():
    assert rl.espera_backoff(0, rng=lambda: 0.0) == 0.5 and rl.espera_backoff(0, rng=lambda: 1.0) == 1.0
    assert [rl.espera_backoff(i, rng=lambda: 1.0) for i in range(8)] == [1, 2, 4, 8, 16, 32, 60, 60]
    assert all(30 <= rl.espera_backoff(20) <= 60 for _ in range(50))


# ---------------------------------------------------------------- agrupado, cola acotada y snapshots

def test_envios_agrupados_cada_lote():
    trades = [("NVDA", 180 + i / 100, f"2026-10-26T14:00:{i:02d}Z") for i in range(50)]

    async def caso():
        async with entorno(AlpacaFalso(trades=trades)) as r:
            ws = await pestana(r)
            vistos = await recibir_hasta(ws, lambda m, _v: m.get("precios", {}).get("NVDA", {}).get("p") == 180.49, 4)
            lotes = [m for m in vistos if m.get("tipo") == "lote" and "NVDA" in m["precios"]]
            assert 1 <= len(lotes) <= 5  # 50 trades → pocos lotes (cada 100 ms en la prueba)
            assert lotes[-1]["precios"]["NVDA"]["p"] == 180.49
            assert lotes[-1]["precios"]["NVDA"]["h"] == 180.49 and lotes[-1]["precios"]["NVDA"]["l"] == 180.0
            await ws.close()
    correr(caso())


def test_cola_acotada_descarta_lo_mas_viejo():
    async def caso():
        p = rl._Pestana(ws=None, maximo=2)
        assert p.poner({"n": 1}) and p.poner({"n": 2})
        assert p.poner({"n": 3}) is False
        assert [p.cola.get_nowait()["n"] for _ in range(2)] == [2, 3]
    correr(caso())


def test_snapshot_rest_para_el_resto_y_registro_de_cierre(tmp_path):
    def snap(simbolos):
        assert "DIA" in simbolos and "NVDA" in simbolos
        return {"DIA": {"latestTrade": {"p": 470.1, "t": "2026-10-26T19:59:58.5Z"},
                        "dailyBar": {"t": "2026-10-26T04:00:00Z", "o": 468.0, "h": 471.0, "l": 467.5, "c": 470.1}},
                "OTRO": {"latestTrade": {"p": 1, "t": T0}}}

    async def caso():
        async with entorno(AlpacaFalso(), tmp_path=tmp_path, snapshot=snap) as r:
            ws = await pestana(r)
            vistos = await recibir_hasta(ws, lambda m, _v: "DIA" in m.get("precios", {}))
            dia = vistos[-1]["precios"]["DIA"]
            assert dia["p"] == 470.1 and dia["origen"] == "rest" and (dia["o"], dia["h"], dia["l"]) == (468.0, 471.0, 467.5)
            assert "OTRO" not in r.estado.precios  # solo símbolos pedidos
            await ws.close()
        reg = json.loads((tmp_path / "cierre_iex_2026-10-26.json").read_text(encoding="utf-8"))
        assert reg["tickers"]["DIA"]["ultimo_1600"]["p"] == 470.1 and reg["tickers"]["DIA"]["dailyBar_c"] == 470.1
        assert "NO es dato del modelo" in reg["nota"]
    correr(caso())


def test_modo_prueba_no_guarda_nada(tmp_path):
    async def caso():
        falso = AlpacaFalso(trades=[("FAKEPACA", 134.56, "2026-10-25T01:43:57.685260545Z")])
        async with entorno(falso, tmp_path=tmp_path, modo="prueba") as r:
            assert r.simbolos == ["FAKEPACA"] and r.rest == []
            ws = await pestana(r)
            vistos = await recibir_hasta(ws, lambda m, _v: "FAKEPACA" in m.get("precios", {}))
            assert vistos[-1]["precios"]["FAKEPACA"]["p"] == 134.56 and vistos[-1]["meta"]["modo"] == "prueba"
            assert vistos[-1]["meta"]["abierto"] is True
            await ws.close()
        assert sorted(p.name for p in tmp_path.iterdir()) == []
    correr(caso())


# ---------------------------------------------------------------- estado (puro)

def test_estado_vela_del_dia_cierre_1600_y_mercado_abierto():
    lunes_10 = dt.datetime(2026, 10, 26, 14, 0, tzinfo=dt.timezone.utc).timestamp()
    e = Estado(reloj=lambda: lunes_10)
    assert e.mercado_abierto() is False  # sin operaciones del día todavía
    e.trade("NVDA", 100.0, "2026-10-26T12:30:00Z")  # 8:30 ET preapertura: precio sí, vela no
    assert e.precios["NVDA"]["p"] == 100.0 and e.precios["NVDA"]["o"] is None
    e.trade("NVDA", 101.0, "2026-10-26T13:30:00.123456789Z")  # 9:30 ET
    e.trade("NVDA", 99.0, "2026-10-26T15:00:00Z")
    e.trade("NVDA", 98.0, "2026-10-26T14:00:00Z")  # llega tarde: se ignora
    f = e.precios["NVDA"]
    assert (f["o"], f["h"], f["l"], f["p"]) == (101.0, 101.0, 99.0, 99.0)
    e.trade("NVDA", 102.0, "2026-10-26T20:00:00Z")  # 16:00:00 ET: cuenta para el cierre IEX
    e.trade("NVDA", 103.0, "2026-10-26T20:05:00Z")  # poscierre: precio sí, cierre 16:00 no, vela no
    # la vela del día es la sesión regular [9:30, 16:00): el trade de las 16:00:00 cuenta para el cierre IEX, no para h
    assert e.cierre_1600["NVDA"]["p"] == 102.0 and e.precios["NVDA"]["p"] == 103.0 and e.precios["NVDA"]["h"] == 101.0
    assert e.mercado_abierto() is True
    sabado = dt.datetime(2026, 10, 24, 15, 0, tzinfo=dt.timezone.utc).timestamp()
    assert Estado(reloj=lambda: sabado).mercado_abierto() is False
    e2 = Estado(reloj=lambda: lunes_10)
    e2.trade("SPY", 760.1, "2026-10-23T20:09:15Z")  # viernes: no abre el lunes
    assert e2.mercado_abierto() is False
