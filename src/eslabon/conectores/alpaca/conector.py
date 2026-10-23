"""Conector de Alpaca Market Data hacia bronze.

Endpoints (docs/CATALOGO-ENDPOINTS.md, filas ALP-BARS y ALP-CA; host `https://data.alpaca.markets`):

- `GET /v2/stocks/bars`  `symbols, timeframe=1Day|1Min, start, end, limit<=10000, adjustment=raw, feed, sort=asc,
  page_token`  -> `{"bars": {"SPY": [{"t","o","h","l","c","v","n","vw"}]}, "next_page_token"}`
- `GET /v1/corporate-actions`  `symbols, start, end (fechas), limit<=1000, sort=asc, page_token`
  -> `{"corporate_actions": {"forward_splits": [...], "cash_dividends": [...], ...}, "next_page_token"}`

Datasets en bronze (`bronze/alpaca/<dataset>/...`): `barras_1d`, `barras_1min`, `acciones_corporativas`.

Límites: plan gratuito (Basic) 200 peticiones/min; usamos 180/min por proceso y concurrencia reservada 1 en Lambda.
`feed=sip` (consolidado) en Basic no deja pedir los últimos 15 minutos: el fin de cada rango se recorta a
"ahora - 16 min". `feed=iex` es tiempo real pero solo ~2-3 % del volumen (sirve para SPY/QQQ, no para OHLCV diario).

Todo lo que responde la API es dato: se valida la forma JSON, se cuenta y se guarda tal cual.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import time
from typing import Callable

from eslabon.conectores.comun import bronze, fechas
from eslabon.conectores.comun.http import ClienteHTTP, ClienteUrllib, ErrorHTTP, LimitadorTasa, pedir
from eslabon.conectores.comun.trabajo import ResultadoPagina, Trabajo
from eslabon.conectores.comun.universo import Universo, para_alpaca, trozos
from eslabon.escritores import Escritor

VERSION = "0.1.0"
FUENTE = "alpaca"
HOST_DATOS = "https://data.alpaca.markets"
URL_BARRAS = f"{HOST_DATOS}/v2/stocks/bars"
URL_ACCIONES = f"{HOST_DATOS}/v1/corporate-actions"

DATASETS = ("barras_1d", "barras_1min", "acciones_corporativas")
TIMEFRAME = {"barras_1d": "1Day", "barras_1min": "1Min"}
LIMITE_BARRAS = 10000
LIMITE_ACCIONES = 1000
SIMBOLOS_POR_PETICION = 40
PETICIONES_POR_MINUTO = 180  # plan gratuito: 200/min
RETRASO_SIP = dt.timedelta(minutes=16)
DIAS_ATRAS_DIARIO = 10  # el diario relee ~2 semanas: captura correcciones del proveedor
DIAS_ADELANTE_ACCIONES = 90  # acciones anunciadas a futuro (lo que se sabía ese día)

log = logging.getLogger("eslabon.alpaca")


# ---------------------------------------------------------------- plan de items


def _item_barras(dataset: str, simbolos: list[str], ini: dt.date, fin: dt.date, feed: str) -> dict:
    return {
        "id": f"{dataset}:{ini}:{fin}:{','.join(simbolos)}",
        "dataset": dataset,
        "simbolos": simbolos,
        "inicio": ini.isoformat(),
        "fin": fin.isoformat(),
        "feed": feed,
    }


def _item_acciones(simbolos: list[str], ini: dt.date, fin: dt.date) -> dict:
    return {
        "id": f"acciones_corporativas:{ini}:{fin}:{','.join(simbolos)}",
        "dataset": "acciones_corporativas",
        "simbolos": simbolos,
        "inicio": ini.isoformat(),
        "fin": fin.isoformat(),
    }


def planear(
    universo: Universo,
    *,
    modo: str,
    desde: dt.date,
    hasta: dt.date,
    datasets: tuple[str, ...] = DATASETS,
    feed: str = "sip",
    simbolos: list[str] | None = None,
) -> list[dict]:
    """Items del trabajo. Histórico: 1Day por trozos de símbolos y rango completo; 1Min por símbolo y año."""
    # `simbolos` (opcional, del evento) reemplaza ambas listas: sirve para cargas puntuales.
    diario = [para_alpaca(s) for s in (simbolos or universo.diario)]
    minuto = [para_alpaca(s) for s in (simbolos or universo.minuto)]
    items: list[dict] = []
    for ds in datasets:
        if ds not in DATASETS:
            raise ValueError(f"dataset desconocido: {ds}")
        if ds == "barras_1d":
            ini = desde - dt.timedelta(days=DIAS_ATRAS_DIARIO) if modo == "diario" else desde
            for grupo in trozos(diario, SIMBOLOS_POR_PETICION):
                items.append(_item_barras(ds, grupo, ini, hasta, feed))
        elif ds == "barras_1min":
            for s in minuto:
                for ini, fin in fechas.rangos_anuales(desde, hasta):
                    items.append(_item_barras(ds, [s], ini, fin, feed))
        else:
            ini = desde - dt.timedelta(days=DIAS_ATRAS_DIARIO) if modo == "diario" else desde
            fin = hasta + dt.timedelta(days=DIAS_ADELANTE_ACCIONES) if modo == "diario" else hasta
            for grupo in trozos(diario, SIMBOLOS_POR_PETICION):
                items.append(_item_acciones(grupo, ini, fin))
    return items


# ---------------------------------------------------------------- parámetros de petición


def params_de(item: dict, ahora: dt.datetime) -> tuple[str, dict]:
    """URL y parámetros (sin credenciales) de un item."""
    if item["dataset"] == "acciones_corporativas":
        return URL_ACCIONES, {
            "symbols": ",".join(item["simbolos"]),
            "start": item["inicio"],
            "end": item["fin"],
            "limit": str(LIMITE_ACCIONES),
            "sort": "asc",
        }
    ini = fechas.inicio_dia_et(fechas.parse_fecha(item["inicio"]))
    fin = fechas.fin_dia_et(fechas.parse_fecha(item["fin"]))
    if item.get("feed") == "sip":
        fin = max(ini, min(fin, ahora - RETRASO_SIP))  # Basic no deja pedir los últimos 15 min de SIP
    return URL_BARRAS, {
        "symbols": ",".join(item["simbolos"]),
        "timeframe": TIMEFRAME[item["dataset"]],
        "start": fechas.iso_utc(ini),
        "end": fechas.iso_utc(fin),
        "limit": str(LIMITE_BARRAS),
        "adjustment": "raw",  # CRUDO: el ajuste lo hacemos nosotros (eslabon.datos.ajuste)
        "feed": item.get("feed", "sip"),
        "sort": "asc",
    }


def contar(dataset: str, datos) -> tuple[int, list[str]]:
    """Valida la forma de la respuesta y regresa (filas, símbolos con datos). Lanza ValueError si no cuadra."""
    if not isinstance(datos, dict):
        raise ValueError(f"se esperaba un objeto JSON y llegó {type(datos).__name__}")
    if dataset == "acciones_corporativas":
        grupos = datos.get("corporate_actions") or {}
        if not isinstance(grupos, dict):
            raise ValueError("corporate_actions no es un objeto")
        filas = [x for lista in grupos.values() if isinstance(lista, list) for x in lista]
        simbolos = {
            str(x.get("symbol") or x.get("old_symbol") or x.get("acquiree_symbol") or "")
            for x in filas
            if isinstance(x, dict)
        }
        return len(filas), sorted(simbolos - {""})
    barras = datos.get("bars") or {}
    if not isinstance(barras, dict):
        raise ValueError("bars no es un objeto {símbolo: [barras]}")
    return sum(len(v) for v in barras.values() if isinstance(v, list)), sorted(barras)


# ---------------------------------------------------------------- ejecución


class ConectorAlpaca:
    def __init__(
        self,
        escritor: Escritor,
        credenciales: dict,
        *,
        http: ClienteHTTP | None = None,
        reloj: Callable[[], dt.datetime] | None = None,
        dormir: Callable[[float], None] = time.sleep,
        limitador: LimitadorTasa | None = None,
        tiempo_restante=None,
    ):
        self.escritor = escritor
        self._encabezados = {"APCA-API-KEY-ID": credenciales["key_id"], "APCA-API-SECRET-KEY": credenciales["secret"]}
        self.http = http or ClienteUrllib()
        self.reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
        self.dormir = dormir
        self.limitador = limitador or LimitadorTasa(PETICIONES_POR_MINUTO, 60.0, dormir=dormir)
        self.tiempo_restante = tiempo_restante
        self._trabajo_id = None

    def __repr__(self) -> str:
        return "ConectorAlpaca(llaves=***)"

    def pagina(self, item: dict, cursor: str | None, secuencia: int) -> ResultadoPagina:
        ahora = self.reloj()
        url, params = params_de(item, ahora)
        if cursor:
            params["page_token"] = cursor
        solicitud = {"url": url, "params": params}
        comun = dict(conector="alpaca", version=VERSION, fuente=FUENTE, dataset=item["dataset"], ahora=ahora,
                     secuencia=secuencia, solicitud=solicitud)
        extra = {"trabajo": self._trabajo_id, "item": item["id"], "pagina_de": cursor}
        try:
            resp = pedir(self.http, url, params, self._encabezados, limitador=self.limitador, dormir=self.dormir,
                         tiempo_restante=self.tiempo_restante)
        except ErrorHTTP as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=e.status,
                                       extra={**extra, "cuerpo_error": e.cuerpo.decode("utf-8", "replace")},
                                       error=str(e))
            raise
        try:
            datos = json.loads(resp.cuerpo.decode("utf-8"))
            filas, simbolos = contar(item["dataset"], datos)
            siguiente = datos.get("next_page_token") or None
        except Exception as e:  # respuesta rara: se guarda el manifiesto de error (sin el cuerpo completo)
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=resp.status, extra=extra,
                                       error=f"respuesta inválida: {type(e).__name__}: {e}")
            raise
        reg = bronze.guardar_observacion(
            self.escritor, **comun, cuerpo=resp.cuerpo, http_status=resp.status,
            extra={**extra, "filas": filas, "simbolos": simbolos, "siguiente_pagina": siguiente},
        )
        if reg["error"]:
            raise RuntimeError(reg["error"])
        return ResultadoPagina(siguiente)

    def correr(self, trabajo_id: str, items: list[dict]) -> dict:
        self._trabajo_id = trabajo_id
        t = Trabajo(self.escritor, fuente=FUENTE, trabajo=trabajo_id, items=items, reloj=self.reloj)
        return t.correr(self.pagina)
