"""Handler de Lambda del conector de FRED (`eslabon-fred-conector`).

Variables de entorno (las pone Terraform):

    ESLABON_BUCKET_BRONZE   bucket de bronze
    ESLABON_SSM_PREFIJO     p. ej. /eslabon/lab -> lee fred/api_key (SecureString; la crea Kike)
    ESLABON_FRED_SERIES     {"version", "series": [...]} (de config/fred_series.json)

Evento (todo opcional):

    {"modo": "diario" | "historico",
     "fecha": "AAAA-MM-DD",        # diario: fecha de tiempo real (por defecto, hoy en Nueva York)
     "desde": "AAAA-MM-DD",        # histórico: observation_start (por defecto, toda la historia)
     "series": ["DGS10", ...],     # reemplaza la lista (cargas puntuales)
     "trabajo": "id"}              # reanudar un trabajo específico

Trabajos: `diario-<fecha>` e `historico-<versión de series>[-<desde>]`; reinvocar con el mismo id reanuda. La carga
histórica completa son ~30-60 peticiones (60/min): cabe en una invocación; si no, la siguiente sigue donde quedó.
"""

from __future__ import annotations

import datetime as dt
import logging
import os
import re

from eslabon.conectores.comun import credenciales, fechas
from eslabon.conectores.comun.lambda_util import cerrar, tiempo_restante_de
from eslabon.conectores.comun.trabajo import cargar_estado
from eslabon.conectores.fred import conector
from eslabon.escritores import Escritor, EscritorS3

logging.getLogger("eslabon").setLevel(logging.INFO)
_ID = re.compile(r"^[A-Za-z0-9_.,\-]{1,120}$")


def interpretar(evento, version: str, series: list[str], ahora: dt.datetime) -> dict:
    evento = evento if isinstance(evento, dict) else {}
    modo = evento.get("modo", "diario")
    if modo not in ("diario", "historico"):
        raise ValueError("modo debe ser 'diario' o 'historico'")
    pedidas = evento.get("series")
    if pedidas is not None:
        if not isinstance(pedidas, list) or not all(isinstance(s, str) and re.fullmatch(r"[A-Z0-9_]{1,30}", s)
                                                    for s in pedidas):
            raise ValueError("'series' debe ser una lista de IDs de FRED")
        series = pedidas
    fecha = fechas.parse_fecha(evento["fecha"]) if evento.get("fecha") else fechas.fecha_et(ahora)
    desde = fechas.parse_fecha(evento["desde"]).isoformat() if evento.get("desde") else None
    if modo == "diario":
        trabajo = f"diario-{fecha}"
    else:
        trabajo = f"historico-{version}" + (f"-{desde}" if desde else "")
    if pedidas:
        trabajo += f"-s{len(series)}-" + ",".join(series)[:40]
    trabajo = evento.get("trabajo") or trabajo
    if not _ID.match(trabajo):
        raise ValueError(f"identificador de trabajo inválido: {trabajo!r}")
    return {"modo": modo, "trabajo": trabajo, "fecha": fecha, "desde": desde, "series": series}


def ejecutar(evento, contexto, *, escritor: Escritor | None = None, entorno=None, http=None, reloj=None,
             dormir=None, cliente_ssm=None) -> dict:
    entorno = os.environ if entorno is None else entorno
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    version, series = conector.cargar_series(entorno)
    pet = interpretar(evento, version, series, reloj())
    escritor = escritor or EscritorS3(entorno["ESLABON_BUCKET_BRONZE"])
    previo = cargar_estado(escritor, conector.FUENTE, pet["trabajo"])
    if previo is not None and previo.get("completo"):
        resumen = {"trabajo": pet["trabajo"], "fuente": conector.FUENTE, "completo": True, "detenido_por": None,
                   "peticiones_tanda": 0, "fallidos": previo.get("fallidos", {}), "modo": pet["modo"]}
        return cerrar(resumen, len(previo.get("fallidos", {})), "eslabon.fred")
    cred = credenciales.obtener(credenciales.FRED, "fred", entorno=entorno, cliente_ssm=cliente_ssm)
    items = conector.planear(pet["series"], modo=pet["modo"], fecha=pet["fecha"], desde=pet["desde"])
    extras = {"reloj": reloj, "tiempo_restante": tiempo_restante_de(contexto)}
    if dormir is not None:
        extras["dormir"] = dormir
    c = conector.ConectorFred(escritor, cred, http=http, **extras)
    resumen = c.correr(pet["trabajo"], items)
    resumen.update({"modo": pet["modo"], "series_version": version})
    return cerrar(resumen, len((previo or {}).get("fallidos", {})), "eslabon.fred")


def handler(evento, contexto):
    return ejecutar(evento, contexto)
