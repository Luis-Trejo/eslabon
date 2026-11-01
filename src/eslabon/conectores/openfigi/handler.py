"""Handler de Lambda del conector de OpenFIGI (`eslabon-openfigi-conector`).

Variables de entorno: `ESLABON_BUCKET_BRONZE`, `ESLABON_SSM_PREFIJO` (lee `openfigi/api_key`, SecureString; la crea Kike),
`ESLABON_UNIVERSO` (los 72 tickers).

Evento (todo opcional): `{"fecha": "AAAA-MM-DD", "simbolos": [...], "trabajo": "id"}`. Trabajo: `semana-<fecha>`.
No hay carga histórica: OpenFIGI solo responde lo que es cierto hoy.
"""

from __future__ import annotations

import datetime as dt
import logging
import os
import re

from eslabon.conectores.comun import credenciales, fechas, universo
from eslabon.conectores.comun.lambda_util import cerrar, tiempo_restante_de
from eslabon.conectores.comun.trabajo import cargar_estado
from eslabon.conectores.openfigi import conector
from eslabon.escritores import Escritor, EscritorS3

logging.getLogger("eslabon").setLevel(logging.INFO)
LOG = "eslabon.openfigi"
_ID = re.compile(r"^[A-Za-z0-9_.,\-]{1,120}$")


def interpretar(evento, tickers: tuple[str, ...], ahora: dt.datetime) -> dict:
    evento = evento if isinstance(evento, dict) else {}
    fecha = fechas.parse_fecha(evento["fecha"]) if evento.get("fecha") else fechas.fecha_et(ahora)
    pedidos = evento.get("simbolos")
    if pedidos is not None and (not isinstance(pedidos, list) or not all(isinstance(s, str) for s in pedidos)):
        raise ValueError("'simbolos' debe ser una lista de tickers")
    trabajo = f"semana-{fecha}" + (f"-s{len(pedidos)}-" + ",".join(pedidos)[:40] if pedidos else "")
    trabajo = evento.get("trabajo") or trabajo
    if not _ID.match(trabajo):
        raise ValueError(f"identificador de trabajo inválido: {trabajo!r}")
    return {"trabajo": trabajo, "tickers": pedidos or list(tickers)}


def ejecutar(evento, contexto, *, escritor: Escritor | None = None, entorno=None, http=None, reloj=None,
             dormir=None, cliente_ssm=None) -> dict:
    entorno = os.environ if entorno is None else entorno
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    u = universo.cargar(entorno=entorno)
    pet = interpretar(evento, u.diario, reloj())
    escritor = escritor or EscritorS3(entorno["ESLABON_BUCKET_BRONZE"])
    previo = cargar_estado(escritor, conector.FUENTE, pet["trabajo"])
    if previo is not None and previo.get("completo"):
        resumen = {"trabajo": pet["trabajo"], "fuente": conector.FUENTE, "completo": True, "detenido_por": None,
                   "peticiones_tanda": 0, "fallidos": previo.get("fallidos", {})}
        return cerrar(resumen, len(previo.get("fallidos", {})), LOG)
    cred = credenciales.obtener(credenciales.OPENFIGI, "openfigi", entorno=entorno, cliente_ssm=cliente_ssm)
    extras = {"reloj": reloj, "tiempo_restante": tiempo_restante_de(contexto)}
    if dormir is not None:
        extras["dormir"] = dormir
    resumen = conector.ConectorOpenFigi(escritor, cred, http=http, **extras).correr(pet["trabajo"], conector.planear(pet["tickers"]))
    return cerrar(resumen, len((previo or {}).get("fallidos", {})), LOG)


def handler(evento, contexto):
    return ejecutar(evento, contexto)
