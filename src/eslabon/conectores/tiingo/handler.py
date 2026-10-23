"""Handler de Lambda del conector de Tiingo (`eslabon-tiingo-conector`).

Variables de entorno (las pone Terraform):

    ESLABON_BUCKET_BRONZE   bucket de bronze
    ESLABON_SSM_PREFIJO     p. ej. /eslabon/lab -> lee tiingo/token (SecureString)
    ESLABON_UNIVERSO        universo compacto (de config/universo_etapa1.json)

Evento: ver `eslabon.conectores.comun.evento`. Con ~72 tickers y 45 peticiones/hora, tanto el diario como el
histórico necesitan **2 tandas** separadas por al menos una hora; Scheduler las dispara (diario 18:40, 19:40 y
20:40 ET; histórico cada hora mientras su programación esté activa). Una tanda sin trabajo pendiente no gasta cuota.

Historia antes de 2016: `{"modo": "historico", "desde": "2000-01-01", "hasta": "2016-01-29"}` reemplaza el
`historico_desde` del universo (trabajo `historico-2000-01-01-<universo>-2016-01-29`). Tiingo regresa desde el inicio
de cotización si es posterior a `desde`. El traslape con enero de 2016 es a propósito: es el empalme que cuadra
`scripts/cuadres/pre2016.py` contra Alpaca. La cuota guardada en `bronze/_estado/tiingo/_cuota/` es la misma que usa
el diario, así que no conviene correrlo entre 18:40 y 20:40 ET. Ojo (L-010): extender el universo de HOY hacia atrás
agrava el sesgo de selección en acciones individuales; los ETFs de referencia son la parte sana.
"""

from __future__ import annotations

import datetime as dt
import logging
import os

from eslabon.conectores.comun import credenciales, evento as ev, universo as uni
from eslabon.conectores.comun.lambda_util import cerrar, tiempo_restante_de
from eslabon.conectores.comun.trabajo import cargar_estado
from eslabon.conectores.tiingo import conector
from eslabon.escritores import Escritor, EscritorS3

logging.getLogger("eslabon").setLevel(logging.INFO)


def ejecutar(evento, contexto, *, escritor: Escritor | None = None, entorno=None, http=None, reloj=None,
             dormir=None, cliente_ssm=None) -> dict:
    entorno = os.environ if entorno is None else entorno
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    universo = uni.cargar(entorno=entorno)
    pet = ev.interpretar(evento, universo, reloj(), conector.DATASETS)
    escritor = escritor or EscritorS3(entorno["ESLABON_BUCKET_BRONZE"])
    previo = cargar_estado(escritor, conector.FUENTE, pet.trabajo)
    if previo is not None and previo.get("completo"):
        # Nada pendiente: ni se piden credenciales ni se gasta cuota (tandas extra del día son gratis).
        resumen = {"trabajo": pet.trabajo, "fuente": conector.FUENTE, "completo": True, "detenido_por": None,
                   "peticiones_tanda": 0, "fallidos": previo.get("fallidos", {}), "modo": pet.modo}
        return cerrar(resumen, len(previo.get("fallidos", {})), "eslabon.tiingo")
    cred = credenciales.obtener(credenciales.TIINGO, "tiingo", entorno=entorno, cliente_ssm=cliente_ssm)
    items = conector.planear(universo, modo=pet.modo, desde=pet.desde, hasta=pet.hasta, simbolos=pet.simbolos,
                             datasets=pet.datasets)
    extras = {"reloj": reloj, "tiempo_restante": tiempo_restante_de(contexto)}
    if dormir is not None:
        extras["dormir"] = dormir
    c = conector.ConectorTiingo(escritor, cred, http=http, **extras)
    resumen = c.correr(pet.trabajo, items)
    resumen.update({"modo": pet.modo, "universo": universo.version})
    return cerrar(resumen, len((previo or {}).get("fallidos", {})), "eslabon.tiingo")


def handler(evento, contexto):
    return ejecutar(evento, contexto)
