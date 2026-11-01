"""Conector de Banxico SIE-API hacia bronze: FIX (SF43718) y su serie "para pagos" (SF60653), que sirve de cuadre.

    GET https://www.banxico.org.mx/SieAPIRest/service/v1/series/SF43718,SF60653/datos/AAAA-MM-DD/AAAA-MM-DD
        -> {"bmx": {"series": [{"idSerie", "titulo", "datos": [{"fecha": "DD/MM/AAAA", "dato": "18.7962"}, ...]}]}}

- Token solo en el encabezado `Bmx-Token` (la API también acepta `?token=`; aquí nunca: las URLs acaban en logs).
- Límites oficiales (https://www.banxico.org.mx/SieAPIRest/service/v1/doc/limiteConsultas, 2026-11-01): datos
  históricos 200 consultas en 5 minutos y 10,000 al día. Usamos 30 en 5 minutos.
- **histórico:** ventanas de ANIOS_POR_VENTANA años desde 1991 (~8 peticiones). **diario:** los últimos 10 días: si
  Banxico corrige algo reciente, silver lo ve como revisión.

El FIX no tiene vintages: la API solo da el valor de hoy. La regla de cuándo se conoció cada valor vive en
`silver.banxico` (docs/investigacion/21-sec-banxico-openfigi.md, sección Banxico).

La forma exacta de `datos` (`fecha`, `dato`) es de la documentación y de la prueba de Kike (2026-11-01); si cambia, la
validación deja un `.error.json` y el item falla sin guardar basura. Todo lo que regresa la API es dato.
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
from eslabon.escritores import Escritor

VERSION = "0.1.0"
FUENTE = "banxico"
DATASET = "fix"
SERIES = ("SF43718", "SF60653")
URL_BASE = "https://www.banxico.org.mx/SieAPIRest/service/v1/series/"
INICIO_HISTORIA = dt.date(1991, 11, 1)
ANIOS_POR_VENTANA = 5
DIAS_ATRAS_DIARIO = 10

log = logging.getLogger("eslabon.banxico")


def planear(*, modo: str, fecha: dt.date, desde: dt.date | None = None) -> list[dict]:
    if modo == "diario":
        return [{"id": f"diario:{fecha}", "modo": modo, "ini": (fecha - dt.timedelta(days=DIAS_ATRAS_DIARIO)).isoformat(),
                 "fin": fecha.isoformat()}]
    if modo != "historico":
        raise ValueError("modo debe ser 'diario' o 'historico'")
    items, ini = [], desde or INICIO_HISTORIA
    while ini <= fecha:
        fin = min(dt.date(ini.year + ANIOS_POR_VENTANA, ini.month, 1) - dt.timedelta(days=1), fecha)
        items.append({"id": f"historico:{ini}", "modo": modo, "ini": ini.isoformat(), "fin": fin.isoformat()})
        ini = fin + dt.timedelta(days=1)
    return items


def validar(datos) -> dict[str, list[dict]]:
    """Serie -> filas. Sin `datos` en una serie = sin observaciones en esa ventana. Lanza ValueError si la forma cambió."""
    if not isinstance(datos, dict) or "error" in datos:
        raise ValueError(f"Banxico respondió un error con HTTP 200: {str(datos)[:200]}")
    series = (datos.get("bmx") or {}).get("series")
    if not isinstance(series, list) or not series:
        raise ValueError("falta bmx.series")
    salida = {}
    for s in series:
        filas = s.get("datos") or []
        if not isinstance(filas, list) or any("fecha" not in f or "dato" not in f for f in filas):
            raise ValueError(f"forma inesperada en {s.get('idSerie')}")
        salida[str(s.get("idSerie"))] = filas
    return salida


def _censurar(texto: bytes | str, llave: str) -> str:
    t = texto.decode("utf-8", "replace") if isinstance(texto, bytes) else texto
    return t.replace(llave, "***") if llave else t


class ConectorBanxico:
    def __init__(self, escritor: Escritor, credenciales: dict, *, http: ClienteHTTP | None = None,
                 reloj: Callable[[], dt.datetime] | None = None, dormir: Callable[[float], None] = time.sleep,
                 tiempo_restante=None, limitador: LimitadorTasa | None = None):
        self.escritor = escritor
        self._token = credenciales["token"]
        self.http = http or ClienteUrllib()
        self.reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
        self.dormir = dormir
        self.tiempo_restante = tiempo_restante
        self.limitador = limitador or LimitadorTasa(30, 300.0, dormir=dormir)
        self._trabajo_id = None

    def __repr__(self) -> str:
        return "ConectorBanxico(token=***)"

    def pagina(self, item: dict, cursor: str | None, secuencia: int) -> ResultadoPagina:
        url = f"{URL_BASE}{','.join(SERIES)}/datos/{item['ini']}/{item['fin']}"
        comun = dict(conector="banxico", version=VERSION, fuente=FUENTE, dataset=DATASET, ahora=self.reloj(),
                     secuencia=secuencia, solicitud={"url": url, "params": {}})
        extra = {"trabajo": self._trabajo_id, "item": item["id"], "fase": item["modo"], "ventana": [item["ini"], item["fin"]]}
        try:
            resp = pedir(self.http, url, None, {"Bmx-Token": self._token, "Accept": "application/json"},
                         limitador=self.limitador, reintentos=3, dormir=self.dormir, tiempo_restante=self.tiempo_restante)
            if self._token and self._token.encode("utf-8") in resp.cuerpo:
                raise ValueError("la respuesta contiene el token: no se guarda")
            filas = validar(json.loads(resp.cuerpo.decode("utf-8")))
        except SinTiempo:
            raise
        except ErrorHTTP as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=e.status,
                                       extra={**extra, "cuerpo_error": _censurar(e.cuerpo, self._token)},
                                       error=_censurar(str(e), self._token))
            raise
        except ValueError as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=200, extra=extra,
                                       error=f"respuesta inválida: {_censurar(str(e), self._token)}")
            raise
        reg = bronze.guardar_observacion(self.escritor, **comun, cuerpo=resp.cuerpo, http_status=resp.status,
                                         extra={**extra, "filas": {k: len(v) for k, v in filas.items()}})
        if reg["error"]:
            raise RuntimeError(reg["error"])
        return ResultadoPagina(None)

    def correr(self, trabajo_id: str, items: list[dict]) -> dict:
        self._trabajo_id = trabajo_id
        return Trabajo(self.escritor, fuente=FUENTE, trabajo=trabajo_id, items=items, reloj=self.reloj).correr(self.pagina)
