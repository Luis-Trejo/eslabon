"""Handler de Lambda del conector de Alpaca (`eslabon-alpaca-conector`).

Variables de entorno (las pone Terraform):

    ESLABON_BUCKET_BRONZE   bucket de bronze
    ESLABON_SSM_PREFIJO     p. ej. /eslabon/lab -> lee alpaca/key_id y alpaca/secret (SecureString)
    ESLABON_UNIVERSO        universo compacto (de config/universo_etapa1.json)
    ESLABON_ALPACA_FEED     sip | iex (por defecto sip)

Evento: ver `eslabon.conectores.comun.evento`. Ejemplos:

    {}                                                    diario de hoy (lo manda Scheduler a las 18:30 ET)
    {"modo": "historico"}                                 backfill desde historico_desde; reinvocar hasta completo
    {"modo": "historico", "datasets": ["barras_1min"]}    solo minutos de SPY/QQQ
"""

from __future__ import annotations

import datetime as dt
import logging
import os

from eslabon.conectores.alpaca import conector
from eslabon.conectores.comun import credenciales, evento as ev, universo as uni
from eslabon.conectores.comun.lambda_util import cerrar, tiempo_restante_de
from eslabon.conectores.comun.trabajo import cargar_estado
from eslabon.escritores import Escritor, EscritorS3

logging.getLogger("eslabon").setLevel(logging.INFO)


def ejecutar(evento, contexto, *, escritor: Escritor | None = None, entorno=None, http=None, reloj=None,
             dormir=None, cliente_ssm=None) -> dict:
    entorno = os.environ if entorno is None else entorno
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    universo = uni.cargar(entorno=entorno)
    pet = ev.interpretar(evento, universo, reloj(), conector.DATASETS)
    feed = str(entorno.get("ESLABON_ALPACA_FEED", "sip")).strip() or "sip"
    if feed not in ("sip", "iex"):
        raise ValueError("ESLABON_ALPACA_FEED debe ser sip o iex")
    escritor = escritor or EscritorS3(entorno["ESLABON_BUCKET_BRONZE"])
    previo = cargar_estado(escritor, conector.FUENTE, pet.trabajo)
    if previo is not None and previo.get("completo"):
        resumen = {"trabajo": pet.trabajo, "fuente": conector.FUENTE, "completo": True, "detenido_por": None,
                   "peticiones_tanda": 0, "fallidos": previo.get("fallidos", {}), "modo": pet.modo}
        return cerrar(resumen, len(previo.get("fallidos", {})), "eslabon.alpaca")
    cred = credenciales.obtener(credenciales.ALPACA, "alpaca", entorno=entorno, cliente_ssm=cliente_ssm)
    items = conector.planear(universo, modo=pet.modo, desde=pet.desde, hasta=pet.hasta, datasets=pet.datasets,
                             feed=feed, simbolos=pet.simbolos)
    extras = {"reloj": reloj, "tiempo_restante": tiempo_restante_de(contexto)}
    if dormir is not None:
        extras["dormir"] = dormir
    c = conector.ConectorAlpaca(escritor, cred, http=http, **extras)
    resumen = c.correr(pet.trabajo, items)
    resumen.update({"modo": pet.modo, "feed": feed, "universo": universo.version})
    return cerrar(resumen, len((previo or {}).get("fallidos", {})), "eslabon.alpaca")


def handler(evento, contexto):
    return ejecutar(evento, contexto)
