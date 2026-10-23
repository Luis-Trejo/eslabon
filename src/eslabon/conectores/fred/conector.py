"""Conector de FRED/ALFRED hacia bronze (series macro diarias con vintages point-in-time).

Endpoints (docs/investigacion/17-fred.md, verificados el 2026-10-23):

    GET https://api.stlouisfed.org/fred/series/vintagedates?series_id=X&file_type=json&limit=10000&offset=N
        -> {"count", "offset", "limit", "vintage_dates": ["AAAA-MM-DD", ...]}
    GET https://api.stlouisfed.org/fred/series/observations?series_id=X&file_type=json&realtime_start=A
            &realtime_end=B&limit=100000&offset=N[&observation_start=C]
        -> {"count", "offset", "limit", "observations": [{"realtime_start", "realtime_end", "date", "value"}, ...]}

`value` es texto; `"."` = sin dato. Con `output_type=1` (por omisión) cada fila es un periodo de tiempo real: el valor
que se conocía para `date` entre `realtime_start` y `realtime_end` (`9999-12-31` = sigue vigente). Así se reconstruye
qué se sabía cada día (ALFRED).

Modos:
- **historico:** por serie, primero todas las fechas de vintage y luego las observaciones por ventanas de tiempo real
  de <= 1,000 vintages (la documentación limita algunas consultas a 2,000 vintages en JSON; con ventanas no importa si
  ese límite aplica o no a `output_type=1`). Si ALFRED no tiene vintages, una sola ventana completa.
- **diario:** por serie, las observaciones de los últimos 30 días tal como se conocen HOY (`realtime_start =
  realtime_end = fecha`). Silver junta todo: lo que FRED revise después aparece como un periodo nuevo.

Límites (EVIDENCIA, https://fred.stlouisfed.org/docs/api/fred/errors.html, 2026-10-23): "Up to 120 requests per
minute"; usamos 60/min. `limit` máximo 100,000 en observaciones y 10,000 en vintagedates.

La llave va en el parámetro `api_key` (FRED no acepta encabezado): se agrega SOLO al llamar; lo que se guarda en el
manifiesto (`solicitud`) va sin ella, los errores se censuran y, si una respuesta trajera la llave, no se guarda.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import time
from pathlib import Path
from typing import Callable, Mapping

from eslabon.conectores.comun import bronze
from eslabon.conectores.comun.http import ClienteHTTP, ClienteUrllib, ErrorHTTP, LimitadorTasa, SinTiempo, pedir
from eslabon.conectores.comun.trabajo import ResultadoPagina, Trabajo
from eslabon.escritores import Escritor

VERSION = "0.1.0"
FUENTE = "fred"
DATASET_OBS = "observaciones"
DATASET_VINT = "vintages"
URL_OBS = "https://api.stlouisfed.org/fred/series/observations"
URL_VINT = "https://api.stlouisfed.org/fred/series/vintagedates"
LIMITE_MINUTO = 60  # oficial: 120/min
LIMITE_FILAS = 100_000  # máximo de `limit` en observaciones
LIMITE_VINTAGES = 10_000  # máximo de `limit` en vintagedates
VINTAGES_POR_VENTANA = 1_000
DIAS_ATRAS_DIARIO = 30
REALTIME_MIN = "1776-07-04"
REALTIME_MAX = "9999-12-31"
RUTA_SERIES = Path(__file__).resolve().parents[4] / "config" / "fred_series.json"

log = logging.getLogger("eslabon.fred")


# ------------------------------------------------------------------ series
def cargar_series(entorno: Mapping[str, str] | None = None, ruta: Path | None = None) -> tuple[str, list[str]]:
    """(versión, IDs). En Lambda vienen en `ESLABON_FRED_SERIES` (Terraform lee config/fred_series.json)."""
    import os
    import re

    entorno = os.environ if entorno is None else entorno
    texto = str(entorno.get("ESLABON_FRED_SERIES", "")).strip()
    d = json.loads(texto) if texto else json.loads(Path(ruta or RUTA_SERIES).read_text(encoding="utf-8"))
    ids = [s["id"] if isinstance(s, dict) else s for s in d["series"]]
    for s in ids:
        if not re.fullmatch(r"[A-Z0-9_]{1,30}", s):
            raise ValueError(f"ID de serie inválido: {s!r}")
    return str(d["version"]), ids


# ------------------------------------------------------------------ plan
def planear(series: list[str], *, modo: str, fecha: dt.date | None = None, desde: str | None = None) -> list[dict]:
    if modo == "diario":
        if fecha is None:
            raise ValueError("diario requiere fecha")
        return [{"id": f"diario:{s}", "serie": s, "modo": "diario", "fecha": fecha.isoformat(),
                 "observation_start": (fecha - dt.timedelta(days=DIAS_ATRAS_DIARIO)).isoformat()} for s in series]
    if modo == "historico":
        return [{"id": f"historico:{s}", "serie": s, "modo": "historico", "observation_start": desde}
                for s in series]
    raise ValueError("modo debe ser 'diario' o 'historico'")


def ventanas(cortes: list[str]) -> list[list[str]]:
    """Ventanas de tiempo real [inicio, fin] a partir de los vintages que abren cada trozo (ordenados)."""
    if not cortes:
        return [[REALTIME_MIN, REALTIME_MAX]]
    salida = []
    for i, ini in enumerate(cortes):
        fin = (dt.date.fromisoformat(cortes[i + 1]) - dt.timedelta(days=1)).isoformat() if i + 1 < len(cortes) \
            else REALTIME_MAX
        salida.append([ini, fin])
    return salida


def validar(datos, campo: str) -> tuple[int, list]:
    """Regresa (count total, lista de la página). Lanza ValueError si la forma no es la documentada."""
    if not isinstance(datos, dict):
        raise ValueError(f"se esperaba un objeto JSON y llegó {type(datos).__name__}")
    if "error_message" in datos or "error_code" in datos:
        raise ValueError(f"FRED respondió un error con HTTP 200: {str(datos.get('error_message'))[:200]}")
    lista = datos.get(campo)
    if not isinstance(lista, list):
        raise ValueError(f"falta la lista '{campo}'")
    count = datos.get("count", len(lista))
    try:
        return int(count), lista
    except (TypeError, ValueError):
        raise ValueError(f"'count' inválido: {count!r}") from None


def _censurar(texto: bytes, llave: str) -> str:
    t = texto.decode("utf-8", "replace")
    return t.replace(llave, "***") if llave else t


# ------------------------------------------------------------------ conector
class ConectorFred:
    def __init__(self, escritor: Escritor, credenciales: dict, *, http: ClienteHTTP | None = None,
                 reloj: Callable[[], dt.datetime] | None = None, dormir: Callable[[float], None] = time.sleep,
                 tiempo_restante=None, limitador: LimitadorTasa | None = None):
        self.escritor = escritor
        self._llave = credenciales["api_key"]
        self.http = http or ClienteUrllib()
        self.reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
        self.dormir = dormir
        self.tiempo_restante = tiempo_restante
        self.limitador = limitador or LimitadorTasa(LIMITE_MINUTO, 60.0, dormir=dormir)
        self._trabajo_id = None

    def __repr__(self) -> str:
        return "ConectorFred(api_key=***)"

    def _pedir(self, url: str, params: dict, dataset: str, secuencia: int, extra: dict, campo: str):
        """Una petición: guarda crudo + manifiesto (sin llave). Regresa (count, lista)."""
        ahora = self.reloj()
        solicitud = {"url": url, "params": params}
        comun = dict(conector="fred", version=VERSION, fuente=FUENTE, dataset=dataset, ahora=ahora,
                     secuencia=secuencia, solicitud=solicitud)
        extra = {"trabajo": self._trabajo_id, **extra}
        try:
            resp = pedir(self.http, url, {**params, "api_key": self._llave}, {}, limitador=self.limitador,
                         reintentos=3, dormir=self.dormir, tiempo_restante=self.tiempo_restante)
            if self._llave and self._llave.encode("utf-8") in resp.cuerpo:
                raise ValueError("la respuesta contiene la llave: no se guarda")
            count, lista = validar(json.loads(resp.cuerpo.decode("utf-8")), campo)
        except SinTiempo:
            raise
        except ErrorHTTP as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=e.status,
                                       extra={**extra, "cuerpo_error": _censurar(e.cuerpo, self._llave)},
                                       error=_censurar(str(e).encode(), self._llave))
            raise
        except ValueError as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=200, extra=extra,
                                       error=f"respuesta inválida: {_censurar(str(e).encode(), self._llave)}")
            raise
        reg = bronze.guardar_observacion(self.escritor, **comun, cuerpo=resp.cuerpo, http_status=resp.status,
                                         extra={**extra, "filas": len(lista), "count": count})
        if reg["error"]:
            raise RuntimeError(reg["error"])
        return count, lista

    def pagina(self, item: dict, cursor: str | None, secuencia: int) -> ResultadoPagina:
        serie = item["serie"]
        base = {"series_id": serie, "file_type": "json"}
        extra = {"item": item["id"], "serie": serie}
        if item["modo"] == "diario":
            offset = int(cursor or 0)
            params = {**base, "realtime_start": item["fecha"], "realtime_end": item["fecha"],
                      "observation_start": item["observation_start"], "limit": str(LIMITE_FILAS),
                      "offset": str(offset)}
            count, lista = self._pedir(URL_OBS, params, DATASET_OBS, secuencia,
                                       {**extra, "fase": "diario", "realtime": [item["fecha"], item["fecha"]],
                                        "offset": offset}, "observations")
            fin = offset + len(lista)
            return ResultadoPagina(str(fin) if lista and fin < count else None)

        estado = json.loads(cursor) if cursor else {"fase": "vint", "offset": 0, "cortes": []}
        if estado["fase"] == "vint":
            offset = estado["offset"]
            params = {**base, "realtime_start": REALTIME_MIN, "realtime_end": REALTIME_MAX,
                      "limit": str(LIMITE_VINTAGES), "offset": str(offset)}
            count, lista = self._pedir(URL_VINT, params, DATASET_VINT, secuencia,
                                       {**extra, "fase": "vintages", "offset": offset}, "vintage_dates")
            cortes = estado["cortes"] + [str(v)[:10] for i, v in enumerate(lista, start=offset)
                                         if i % VINTAGES_POR_VENTANA == 0]
            fin = offset + len(lista)
            if lista and fin < count:
                return ResultadoPagina(json.dumps({"fase": "vint", "offset": fin, "cortes": cortes}))
            return ResultadoPagina(json.dumps({"fase": "obs", "ventanas": ventanas(sorted(cortes)), "i": 0,
                                               "offset": 0, "vintages": fin}))

        i, offset = estado["i"], estado["offset"]
        ini, fin_rt = estado["ventanas"][i]
        params = {**base, "realtime_start": ini, "realtime_end": fin_rt, "limit": str(LIMITE_FILAS),
                  "offset": str(offset)}
        if item.get("observation_start"):
            params["observation_start"] = item["observation_start"]
        count, lista = self._pedir(URL_OBS, params, DATASET_OBS, secuencia,
                                   {**extra, "fase": "historico", "realtime": [ini, fin_rt], "offset": offset,
                                    "ventana": f"{i + 1}/{len(estado['ventanas'])}"}, "observations")
        fin = offset + len(lista)
        if lista and fin < count:
            return ResultadoPagina(json.dumps({**estado, "offset": fin}))
        if i + 1 < len(estado["ventanas"]):
            return ResultadoPagina(json.dumps({**estado, "i": i + 1, "offset": 0}))
        return ResultadoPagina(None)

    def correr(self, trabajo_id: str, items: list[dict]) -> dict:
        self._trabajo_id = trabajo_id
        t = Trabajo(self.escritor, fuente=FUENTE, trabajo=trabajo_id, items=items, reloj=self.reloj)
        return t.correr(self.pagina)
