"""Relay local de solo lectura: UNA conexión al feed IEX gratis → pestañas del front por WebSocket en 127.0.0.1.

Qué hace (D-033, docs/investigacion/20):
- Abre una sola conexión a `wss://stream.data.alpaca.markets/v2/iex` (el plan Basic permite 1) y se suscribe a
  `trades` + `bars` de los 30 símbolos de `config/vivo.json` (tope del plan; se valida al arrancar).
- Los otros tickers del universo (y la vela del día de todos) salen de un snapshot REST `feed=iex` cada 60 s.
- Reparte a las pestañas del front por WebSocket en `127.0.0.1` con envíos agrupados cada ~500 ms y cola acotada por
  pestaña (si una pestaña se atrasa, se descarta el lote más viejo; no se frena a las demás).
- Reconexión con backoff exponencial y jitter (1, 2, 4… hasta 60 s). Errores de Alpaca: 405 (símbolos de más: recorta
  la lista y la pasa a REST), 406 (otra conexión abierta: espera 5 min; a la tercera deja el stream y sigue con REST),
  407 (cliente lento: se registra y se reconecta), 401/402/409 (autenticación o plan: para el stream, sin bucle).

Seguridad (cualquier página abierta en el navegador puede intentar abrir un WebSocket a localhost):
- Escucha solo en 127.0.0.1. Rechaza en el handshake (403) si `Host` no es 127.0.0.1/localhost:<puerto> (DNS
  rebinding) o si `Origin` no es el front de Vite (http://127.0.0.1|localhost:5180, o 5181 de `vite preview`).
- Token aleatorio por arranque (`secrets.token_urlsafe`), que la pestaña manda en su primer mensaje; comparación en
  tiempo constante. El token se escribe solo en `data/vivo/relay.json` (fuera de git, se borra al salir) y el servidor
  de Vite lo entrega en `/__vivo/sesion` únicamente a su propio origen (ver front/vite.config.ts). Nunca se imprime.
- No acepta comandos: después del token, cualquier mensaje que no sea `{"tipo":"ping"}` cierra la conexión (4400).
  No existe código de órdenes: hacia Alpaca solo se mandan `auth` y `subscribe` del feed de datos.
- Las llaves (entorno o SSM, `credenciales_locales`) solo viven en este proceso; nunca se registran.

Los datos en vivo NO son datos del modelo: no tocan bronze ni silver. Solo se guarda, para el cuadre del día siguiente,
el último precio IEX hasta las 16:00 ET y el cierre de la vela diaria IEX en `data/vivo/cierre_iex_<dia>.json`.
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import hmac
import json
import logging
import os
import random
import secrets
import sys
import time
from pathlib import Path

from websockets.asyncio.client import connect
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

from eslabon.vivo.config import RAIZ, ConfigVivo
from eslabon.vivo.estado import Estado

log = logging.getLogger("eslabon.vivo")

DIR_VIVO = RAIZ / "data" / "vivo"
ARCHIVO_SESION = "relay.json"
FATALES = {401: "no autenticado", 402: "autenticación fallida", 409: "el plan no incluye ese feed"}
ESPERA_406 = 300.0
MAX_406 = 3
RECORTE_405 = 5
MAX_COLA = 64
SEG_META = 5.0
SEG_ESTABLE = 30.0
NOTA = ("EN VIVO · IEX (aprox. 4 % del volumen de EE. UU.). Precio indicativo de una sola bolsa; el volumen no se "
        "compara con el consolidado. Solo para ver y aprender: no son datos del modelo. Uso personal, no redistribuir.")


class ErrorFatal(Exception):
    """Autenticación o plan: no tiene caso reintentar en bucle."""


class Conexion406(Exception):
    """Otra conexión al stream ya está abierta con la misma cuenta."""


def espera_backoff(intento: int, rng=random.random, base: float = 1.0, tope: float = 60.0) -> float:
    """Backoff exponencial con jitter: entre 50 % y 100 % de min(tope, base·2^intento)."""
    techo = min(tope, base * (2 ** max(0, intento)))
    return techo * (0.5 + 0.5 * rng())


class _Pestana:
    def __init__(self, ws, maximo: int = MAX_COLA):
        self.ws = ws
        self.cola: asyncio.Queue = asyncio.Queue(maximo)

    def poner(self, msg: dict) -> bool:
        """Encola sin bloquear; si la cola está llena descarta el mensaje más viejo (devuelve False)."""
        descartado = False
        if self.cola.full():
            try:
                self.cola.get_nowait()
                descartado = True
            except asyncio.QueueEmpty:
                pass
        self.cola.put_nowait(msg)
        return not descartado


class Relay:
    def __init__(self, cfg: ConfigVivo, cred, *, modo: str = "iex", token: str | None = None,
                 url_stream: str | None = None, puerto: int | None = None, reloj=time.time, dormir=asyncio.sleep,
                 rng=random.random, pedir_snapshot=None, dir_vivo: Path | None = DIR_VIVO, max_cola: int = MAX_COLA,
                 seg_snapshot: float | None = None):
        if modo not in ("iex", "prueba"):
            raise ValueError("modo debe ser 'iex' o 'prueba'")
        self.cfg = cfg
        self._cred = cred  # nunca se registra
        self.modo = modo
        self.token = token or secrets.token_urlsafe(32)
        self.url_stream = url_stream or (cfg.url_stream_prueba if modo == "prueba" else cfg.url_stream)
        self.simbolos = [cfg.simbolo_prueba] if modo == "prueba" else list(cfg.stream)
        if len(self.simbolos) > cfg.limite:
            raise ValueError(f"{len(self.simbolos)} símbolos y el plan permite {cfg.limite}")
        self.rest = [] if modo == "prueba" else list(cfg.rest)
        self.puerto = cfg.puerto if puerto is None else puerto
        self.dormir, self.rng = dormir, rng
        self.pedir_snapshot = pedir_snapshot or self._snapshot_http
        self.dir_vivo = dir_vivo
        self.max_cola = max_cola
        self.seg_snapshot = cfg.seg_snapshot if seg_snapshot is None else seg_snapshot
        self.estado = Estado(reloj, modo)
        self.estado.simbolos_stream = list(self.simbolos)
        self.estado.simbolos_rest = list(self.rest)
        self.pestanas: set[_Pestana] = set()
        self.conexiones_stream = 0
        self.puerto_real: int | None = None
        self._hosts: frozenset[str] = frozenset()
        self._parar: asyncio.Event | None = None
        self._ws_stream = None

    # ------------------------------------------------------------ servidor local (pestañas del front)
    def _revisar(self, connection, request):
        """Handshake: solo `/`, `Host` local y `Origin` del front. Si no, 403 y no hay WebSocket."""
        host = request.headers.get("Host", "")
        origen = request.headers.get("Origin")
        if request.path != "/":
            return connection.respond(404, "no existe\n")
        if host not in self._hosts:
            log.warning("rechazado: Host no permitido")
            return connection.respond(403, "Host no permitido\n")
        if origen not in self.cfg.origenes:
            log.warning("rechazado: Origin no permitido (%s)", str(origen)[:80])
            return connection.respond(403, "Origin no permitido\n")
        return None

    async def _manejar(self, ws) -> None:
        try:
            m = json.loads(await asyncio.wait_for(ws.recv(), 3))
        except (asyncio.TimeoutError, ConnectionClosed, ValueError, TypeError):
            m = None
        token = m.get("token") if isinstance(m, dict) and m.get("tipo") == "hola" else None
        if not isinstance(token, str) or not hmac.compare_digest(token.encode(), self.token.encode()):
            log.warning("rechazado: token inválido")
            await ws.close(4401, "token invalido")
            return
        p = _Pestana(ws, self.max_cola)
        self.pestanas.add(p)
        self.estado.clientes = len(self.pestanas)
        emisor = asyncio.create_task(self._emisor(p))
        p.poner({"tipo": "hola", "modo": self.modo, "fuente": "IEX", "nota": NOTA, "precios": self.estado.todo(),
                 "meta": self.estado.meta()})
        try:
            async for crudo in ws:
                try:
                    m = json.loads(crudo)
                except (ValueError, TypeError):
                    m = None
                if isinstance(m, dict) and m.get("tipo") == "ping" and len(m) == 1:
                    p.poner({"tipo": "pong"})
                    continue
                # El relay solo reparte datos: no recibe comandos (y no tiene ninguno de órdenes).
                log.warning("cerrada una pestaña: mandó un mensaje no permitido")
                await ws.close(4400, "el relay no acepta comandos")
                break
        except ConnectionClosed:
            pass
        finally:
            self.pestanas.discard(p)
            self.estado.clientes = len(self.pestanas)
            emisor.cancel()

    async def _emisor(self, p: _Pestana) -> None:
        try:
            while True:
                msg = await p.cola.get()
                await p.ws.send(json.dumps(msg, separators=(",", ":")))
        except (ConnectionClosed, asyncio.CancelledError):
            return

    async def _bucle_lotes(self) -> None:
        ultima_meta = 0.0
        while True:
            await asyncio.sleep(self.cfg.ms_lote / 1000)
            precios = self.estado.tomar_lote()
            ahora = time.monotonic()
            if not precios and ahora - ultima_meta < SEG_META:
                continue
            ultima_meta = ahora
            msg = {"tipo": "lote", "precios": precios, "meta": self.estado.meta()}
            for p in list(self.pestanas):
                if not p.poner(msg):
                    self.estado.descartados += 1

    # ------------------------------------------------------------ stream (una sola conexión)
    async def _leer(self, ws, segundos: float = 10) -> list[dict]:
        lote = json.loads(await asyncio.wait_for(ws.recv(), segundos))
        return lote if isinstance(lote, list) else [lote]

    def _revisar_error(self, m: dict) -> None:
        codigo = m.get("code")
        self.estado.error(codigo, m.get("msg", ""))
        if codigo == 406:
            raise Conexion406()
        if codigo in FATALES:
            raise ErrorFatal(f"{codigo} {FATALES[codigo]}")

    async def _autenticar(self, ws) -> None:
        for m in await self._leer(ws):
            if m.get("T") == "error":
                self._revisar_error(m)
        await ws.send(json.dumps({"action": "auth", "key": self._cred["key_id"], "secret": self._cred["secret"]}))
        while True:
            for m in await self._leer(ws):
                if m.get("T") == "error":
                    self._revisar_error(m)
                    raise ErrorFatal(f"error {m.get('code')} al autenticar")
                if m.get("T") == "success" and m.get("msg") == "authenticated":
                    return

    async def _suscribir(self, ws) -> None:
        canales = {c: list(self.simbolos) for c in self.cfg.canales}
        await ws.send(json.dumps({"action": "subscribe", **canales}))

    async def _procesar(self, ws, lote: list[dict]) -> None:
        datos = 0
        for m in lote:
            tipo = m.get("T")
            if tipo == "t":
                datos += 1
                self.estado.trade(str(m.get("S")), m.get("p"), m.get("t"), origen="ws")
            elif tipo in ("b", "u"):
                datos += 1
                self.estado.barra(str(m.get("S")), m)
            elif tipo == "subscription":
                self.estado.simbolos_stream = list(m.get("trades") or [])
            elif tipo == "error":
                codigo = m.get("code")
                if codigo == 405:  # símbolos de más: recorta y pasa los sobrantes a REST
                    self.estado.error(405, m.get("msg", ""))
                    sobran = self.simbolos[-RECORTE_405:]
                    self.simbolos = self.simbolos[:-RECORTE_405]
                    self.rest += [s for s in sobran if s not in self.rest and self.modo != "prueba"]
                    self.estado.simbolos_rest = list(self.rest)
                    log.warning("405: %d símbolos pasan a REST", len(sobran))
                    if self.simbolos:
                        await self._suscribir(ws)
                elif codigo == 407:
                    self.estado.error(407, m.get("msg", ""))
                    log.warning("407: Alpaca dice que el relay lee lento")
                else:
                    self._revisar_error(m)
        if datos:
            self.estado.contar(datos)

    async def _bucle_stream(self) -> None:
        intento, seguidos_406 = 0, 0
        while self.simbolos:
            espera = None
            mensajes_antes = self.estado.mensajes
            inicio = time.monotonic()
            try:
                async with connect(self.url_stream, open_timeout=15, close_timeout=5, max_size=2**22,
                                   ping_interval=20, ping_timeout=20) as ws:
                    self.conexiones_stream += 1
                    self._ws_stream = ws
                    await self._autenticar(ws)
                    await self._suscribir(ws)
                    self.estado.conectado = True
                    seguidos_406 = 0
                    async for crudo in ws:
                        lote = json.loads(crudo)
                        await self._procesar(ws, lote if isinstance(lote, list) else [lote])
                        if not self.simbolos:
                            break
            except ErrorFatal as e:
                log.error("stream detenido: %s (sin reintentos; REST sigue)", e)
                break
            except Conexion406:
                seguidos_406 += 1
                log.error("406: ya hay otra conexión al stream con esta cuenta (%d/%d)", seguidos_406, MAX_406)
                if seguidos_406 >= MAX_406:
                    break
                espera = ESPERA_406
            except Exception as e:  # red, cierre, JSON: se reintenta
                self.estado.error("red", type(e).__name__)
                log.warning("stream caído (%s); reintento con backoff", type(e).__name__)
            finally:
                self.estado.conectado = False
                self._ws_stream = None
            if self.estado.mensajes > mensajes_antes or time.monotonic() - inicio >= SEG_ESTABLE:
                intento = 0  # la conexión fue estable: el backoff empieza de nuevo
            self.estado.reconexiones += 1
            await self.dormir(espera if espera is not None else espera_backoff(intento, self.rng))
            intento += 1
        self.estado.stream_activo = False

    # ------------------------------------------------------------ snapshots REST (resto del universo)
    def _snapshot_http(self, simbolos: list[str]) -> dict:
        import requests

        r = requests.get(self.cfg.url_snapshots, params={"symbols": ",".join(simbolos), "feed": self.cfg.feed},
                         headers={"APCA-API-KEY-ID": self._cred["key_id"], "APCA-API-SECRET-KEY": self._cred["secret"]},
                         timeout=20)
        if r.status_code != 200:
            raise RuntimeError(f"snapshot HTTP {r.status_code}")
        return r.json()

    async def _bucle_snapshots(self) -> None:
        while True:
            simbolos = sorted(set(self.cfg.universo) | set(self.simbolos) | set(self.rest))
            try:
                datos = await asyncio.to_thread(self.pedir_snapshot, simbolos)
                for s, x in (datos or {}).items():
                    if s in simbolos and isinstance(x, dict):
                        self.estado.snapshot(s, x)
                self.estado.ultimo_snapshot = self.estado.reloj()
                self.guardar_cierre()
            except Exception as e:
                self.estado.error("rest", f"{type(e).__name__}: {str(e)[:80]}")
                log.warning("snapshot REST falló (%s)", type(e).__name__)
            await asyncio.sleep(self.seg_snapshot)

    # ------------------------------------------------------------ archivos locales (fuera de git)
    def guardar_cierre(self) -> list[Path]:
        """Último precio IEX hasta las 16:00 ET por ticker y día, para el cuadre contra silver (scripts/vivo/cuadre_vivo.py)."""
        if self.modo == "prueba" or self.dir_vivo is None:
            return []
        escritos = []
        self.dir_vivo.mkdir(parents=True, exist_ok=True)
        for dia, tickers in self.estado.registro_cierre().items():
            ruta = self.dir_vivo / f"cierre_iex_{dia}.json"
            previo = {}
            if ruta.exists():
                try:
                    previo = json.loads(ruta.read_text(encoding="utf-8")).get("tickers", {})
                except ValueError:
                    previo = {}
            for t, v in tickers.items():
                previo.setdefault(t, {}).update(v)
            obj = {"dia": dia, "fuente": "IEX (feed gratis)", "generado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                   "nota": "Solo para el cuadre contra el cierre oficial de silver. NO es dato del modelo.",
                   "tickers": dict(sorted(previo.items()))}
            tmp = ruta.with_suffix(".tmp")
            tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, ruta)
            escritos.append(ruta)
        return escritos

    def _escribir_sesion(self) -> None:
        if self.dir_vivo is None:
            return
        self.dir_vivo.mkdir(parents=True, exist_ok=True)
        ruta = self.dir_vivo / ARCHIVO_SESION
        obj = {"url": f"ws://127.0.0.1:{self.puerto_real}/", "token": self.token, "modo": self.modo, "pid": os.getpid(),
               "inicio": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        tmp = ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj), encoding="utf-8")
        os.replace(tmp, ruta)

    def _borrar_sesion(self) -> None:
        if self.dir_vivo is None:
            return
        ruta = self.dir_vivo / ARCHIVO_SESION
        try:
            if json.loads(ruta.read_text(encoding="utf-8")).get("token") == self.token:
                ruta.unlink()
        except (OSError, ValueError):
            pass

    # ------------------------------------------------------------ ciclo de vida
    async def correr(self, al_listo=None) -> None:
        self._parar = asyncio.Event()
        async with serve(self._manejar, self.cfg.host, self.puerto, process_request=self._revisar, max_size=4096,
                         ping_interval=20, ping_timeout=20) as servidor:
            self.puerto_real = servidor.sockets[0].getsockname()[1]
            self._hosts = frozenset(f"{h}:{self.puerto_real}" for h in ("127.0.0.1", "localhost"))
            self._escribir_sesion()
            tareas = [asyncio.create_task(self._bucle_stream()), asyncio.create_task(self._bucle_lotes())]
            if self.modo != "prueba":
                tareas.append(asyncio.create_task(self._bucle_snapshots()))
            if al_listo:
                al_listo(self)
            try:
                await self._parar.wait()
            finally:
                for t in tareas:
                    t.cancel()
                await asyncio.gather(*tareas, return_exceptions=True)
                self.guardar_cierre()
                self._borrar_sesion()

    def detener(self) -> None:
        if self._parar is not None:
            self._parar.set()


def main(argv: list[str] | None = None) -> int:
    from eslabon.vivo import config
    from eslabon.vivo.credenciales_locales import credenciales_alpaca

    ap = argparse.ArgumentParser(description="Relay local de solo lectura del feed IEX hacia el front (127.0.0.1).")
    ap.add_argument("--prueba", action="store_true", help="stream de prueba v2/test con FAKEPACA (funciona 24/7)")
    ap.add_argument("--puerto", type=int, help="puerto local (por defecto el de config/vivo.json)")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("websockets").setLevel(logging.WARNING)
    cfg = config.cargar()
    cred = credenciales_alpaca()
    relay = Relay(cfg, cred, modo="prueba" if args.prueba else "iex", puerto=args.puerto)

    def listo(r: Relay) -> None:
        log.info("relay en ws://127.0.0.1:%d · modo %s · %d por stream + %d por snapshot REST cada %.0f s",
                 r.puerto_real, r.modo, len(r.simbolos), len(r.rest), r.seg_snapshot)
        log.info("sesión (token) en data/vivo/relay.json; el front la toma de /__vivo/sesion. Ctrl+C para salir.")

    try:
        asyncio.run(relay.correr(listo))
    except KeyboardInterrupt:
        pass
    except OSError as e:
        log.error("no se pudo abrir el puerto %s (¿ya hay otro relay corriendo?): %s", args.puerto or cfg.puerto,
                  type(e).__name__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
