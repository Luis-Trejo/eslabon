"""Conector de OpenFIGI hacia bronze: foto semanal de ticker -> FIGI, para detectar cambios de identidad (L-024).

    POST https://api.openfigi.com/v3/mapping       encabezado X-OPENFIGI-APIKEY
    [{"idType": "TICKER", "idValue": "NVDA", "exchCode": "US"}, ...]
    -> en el mismo orden: [{"data": [{"figi", "compositeFIGI", "shareClassFIGI", "name", "ticker", "exchCode",
                                      "securityType", "securityType2", "marketSector", "securityDescription"}]},
                           {"warning": "No identifier found."}, ...]

Límites (EVIDENCIA, https://www.openfigi.com/api/documentation, 2026-11-01): con llave 250 peticiones por minuto y 100
jobs por petición. Los 72 tickers + controles caben en una sola petición por semana.

`CONTROLES` no son del universo: GOOG sirve para comprobar que GOOGL y GOOG tienen ShareClassFIGI distintos.

OpenFIGI solo dice lo que hoy es cierto; no tiene historia. Por eso se guarda la foto y silver arma `valid_from`: la
identidad anterior a la primera corrida NO está aquí (para eso, `nombre_en_filing` de `sec_filings`).
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import time
from typing import Callable

from eslabon.conectores.comun import bronze
from eslabon.conectores.comun.http import ClienteHTTP, ClienteUrllib, ErrorHTTP, LimitadorTasa, SinTiempo, pedir
from eslabon.conectores.comun.trabajo import ResultadoPagina, Trabajo
from eslabon.conectores.comun.universo import trozos
from eslabon.escritores import Escritor

VERSION = "0.1.0"
FUENTE = "openfigi"
DATASET = "mapeo"
URL = "https://api.openfigi.com/v3/mapping"
JOBS_POR_PETICION = 100
EXCH = "US"
CONTROLES = ("GOOG",)

log = logging.getLogger("eslabon.openfigi")


def planear(tickers: list[str]) -> list[dict]:
    pedidos = list(dict.fromkeys([*tickers, *CONTROLES]))
    return [{"id": f"lote:{i}", "tickers": lote} for i, lote in enumerate(trozos(pedidos, JOBS_POR_PETICION), start=1)]


def jobs(tickers: list[str]) -> list[dict]:
    return [{"idType": "TICKER", "idValue": t, "exchCode": EXCH} for t in tickers]


def validar(datos, esperados: int) -> list[dict]:
    if not isinstance(datos, list) or len(datos) != esperados:
        raise ValueError(f"se esperaba una lista de {esperados} resultados")
    for r in datos:
        if not isinstance(r, dict) or not any(k in r for k in ("data", "warning", "error")):
            raise ValueError("resultado sin data, warning ni error")
    return datos


def _censurar(texto: bytes | str, llave: str) -> str:
    t = texto.decode("utf-8", "replace") if isinstance(texto, bytes) else texto
    return t.replace(llave, "***") if llave else t


class ConectorOpenFigi:
    def __init__(self, escritor: Escritor, credenciales: dict, *, http: ClienteHTTP | None = None,
                 reloj: Callable[[], dt.datetime] | None = None, dormir: Callable[[float], None] = time.sleep,
                 tiempo_restante=None, limitador: LimitadorTasa | None = None):
        self.escritor = escritor
        self._llave = credenciales["api_key"]
        self.http = http or ClienteUrllib()
        self.reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
        self.dormir = dormir
        self.tiempo_restante = tiempo_restante
        self.limitador = limitador or LimitadorTasa(60, 60.0, dormir=dormir)
        self._trabajo_id = None

    def __repr__(self) -> str:
        return "ConectorOpenFigi(api_key=***)"

    def pagina(self, item: dict, cursor: str | None, secuencia: int) -> ResultadoPagina:
        tickers = item["tickers"]
        pedido = jobs(tickers)
        comun = dict(conector="openfigi", version=VERSION, fuente=FUENTE, dataset=DATASET, ahora=self.reloj(),
                     secuencia=secuencia, solicitud={"url": URL, "params": {"jobs": pedido}})
        extra = {"trabajo": self._trabajo_id, "item": item["id"], "tickers": tickers, "controles": list(CONTROLES)}
        try:
            resp = pedir(self.http, URL, None, {"X-OPENFIGI-APIKEY": self._llave, "Content-Type": "application/json"},
                         limitador=self.limitador, reintentos=3, dormir=self.dormir, tiempo_restante=self.tiempo_restante,
                         cuerpo=json.dumps(pedido).encode("utf-8"))
            if self._llave and self._llave.encode("utf-8") in resp.cuerpo:
                raise ValueError("la respuesta contiene la llave: no se guarda")
            validar(json.loads(resp.cuerpo.decode("utf-8")), len(tickers))
        except SinTiempo:
            raise
        except ErrorHTTP as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=e.status,
                                       extra={**extra, "cuerpo_error": _censurar(e.cuerpo, self._llave)},
                                       error=_censurar(str(e), self._llave))
            raise
        except ValueError as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=200, extra=extra,
                                       error=f"respuesta inválida: {_censurar(str(e), self._llave)}")
            raise
        reg = bronze.guardar_observacion(self.escritor, **comun, cuerpo=resp.cuerpo, http_status=resp.status, extra=extra)
        if reg["error"]:
            raise RuntimeError(reg["error"])
        return ResultadoPagina(None)

    def correr(self, trabajo_id: str, items: list[dict]) -> dict:
        self._trabajo_id = trabajo_id
        return Trabajo(self.escritor, fuente=FUENTE, trabajo=trabajo_id, items=items, reloj=self.reloj).correr(self.pagina)
