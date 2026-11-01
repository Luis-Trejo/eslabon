"""Handler de Lambda del conector de Banxico (`eslabon-banxico-conector`).

Variables de entorno: `ESLABON_BUCKET_BRONZE`, `ESLABON_SSM_PREFIJO` (lee `banxico/token`, SecureString; la crea Kike).

Evento (todo opcional): `{"modo": "diario" | "historico", "fecha": "AAAA-MM-DD", "desde": "AAAA-MM-DD", "trabajo": "id"}`.
Trabajos: `diario-<fecha>` e `historico-<desde>`. Reinvocar con el mismo id reanuda. Histórico: ~8 peticiones.
"""

from __future__ import annotations

import datetime as dt
import logging
import os
import re

from eslabon.conectores.banxico import conector
from eslabon.conectores.comun import credenciales, fechas
from eslabon.conectores.comun.lambda_util import cerrar, tiempo_restante_de
from eslabon.conectores.comun.trabajo import cargar_estado
from eslabon.escritores import Escritor, EscritorS3

logging.getLogger("eslabon").setLevel(logging.INFO)
LOG = "eslabon.banxico"
_ID = re.compile(r"^[A-Za-z0-9_.,\-]{1,120}$")


def interpretar(evento, ahora: dt.datetime) -> dict:
    evento = evento if isinstance(evento, dict) else {}
    modo = evento.get("modo", "diario")
    if modo not in ("diario", "historico"):
        raise ValueError("modo debe ser 'diario' o 'historico'")
    fecha = fechas.parse_fecha(evento["fecha"]) if evento.get("fecha") else fechas.fecha_et(ahora)
    desde = fechas.parse_fecha(evento["desde"]) if evento.get("desde") else None
    trabajo = f"diario-{fecha}" if modo == "diario" else f"historico-{desde or conector.INICIO_HISTORIA}"
    trabajo = evento.get("trabajo") or trabajo
    if not _ID.match(trabajo):
        raise ValueError(f"identificador de trabajo inválido: {trabajo!r}")
    return {"modo": modo, "trabajo": trabajo, "fecha": fecha, "desde": desde}


def ejecutar(evento, contexto, *, escritor: Escritor | None = None, entorno=None, http=None, reloj=None,
             dormir=None, cliente_ssm=None) -> dict:
    entorno = os.environ if entorno is None else entorno
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    pet = interpretar(evento, reloj())
    escritor = escritor or EscritorS3(entorno["ESLABON_BUCKET_BRONZE"])
    previo = cargar_estado(escritor, conector.FUENTE, pet["trabajo"])
    if previo is not None and previo.get("completo"):
        resumen = {"trabajo": pet["trabajo"], "fuente": conector.FUENTE, "completo": True, "detenido_por": None,
                   "peticiones_tanda": 0, "fallidos": previo.get("fallidos", {}), "modo": pet["modo"]}
        return cerrar(resumen, len(previo.get("fallidos", {})), LOG)
    cred = credenciales.obtener(credenciales.BANXICO, "banxico", entorno=entorno, cliente_ssm=cliente_ssm)
    extras = {"reloj": reloj, "tiempo_restante": tiempo_restante_de(contexto)}
    if dormir is not None:
        extras["dormir"] = dormir
    items = conector.planear(modo=pet["modo"], fecha=pet["fecha"], desde=pet["desde"])
    resumen = conector.ConectorBanxico(escritor, cred, http=http, **extras).correr(pet["trabajo"], items)
    resumen["modo"] = pet["modo"]
    return cerrar(resumen, len((previo or {}).get("fallidos", {})), LOG)


def handler(evento, contexto):
    return ejecutar(evento, contexto)
