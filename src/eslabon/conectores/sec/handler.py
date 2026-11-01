"""Handler de Lambda del conector de SEC EDGAR (`eslabon-sec-conector`). No usa llaves.

Variables de entorno (las pone Terraform):

    ESLABON_BUCKET_BRONZE   bucket de bronze
    ESLABON_SEC_CONFIG      {"user_agent", "peticiones_por_segundo"} (de config/sec.json)
    ESLABON_SEC_TICKERS     {"version", "historico_desde", "tickers": [...]} (núcleo P0 de config/universo_etapa1.json)

Evento (todo opcional):

    {"modo": "diario" | "historico",
     "fecha": "AAAA-MM-DD",        # diario: por defecto, hoy en Nueva York; revisa los últimos 7 días
     "desde": "AAAA-MM-DD",        # histórico: por defecto `historico_desde` del universo (2016-01-01)
     "hasta": "AAAA-MM-DD",        # histórico: por defecto ayer en Nueva York
     "simbolos": ["NVDA", ...],    # reemplaza al núcleo (cargas puntuales)
     "trabajo": "id"}              # reanudar un trabajo específico

Reinvocar con el mismo id reanuda. La carga histórica no cabe en una invocación (~1,700 peticiones cada 15 min): se
invoca hasta `"completo": true` o se usa la programación `eslabon-sec-historico`. Un 403 de la SEC termina con error.
"""

from __future__ import annotations

import datetime as dt
import logging
import os

from eslabon.conectores.comun.evento import interpretar
from eslabon.conectores.comun.lambda_util import FallaConector, cerrar, tiempo_restante_de
from eslabon.conectores.comun.trabajo import cargar_estado
from eslabon.conectores.comun.universo import Universo
from eslabon.conectores.sec import conector
from eslabon.escritores import Escritor, EscritorS3

logging.getLogger("eslabon").setLevel(logging.INFO)
LOG = "eslabon.sec"


def ejecutar(evento, contexto, *, escritor: Escritor | None = None, entorno=None, http=None, reloj=None, dormir=None) -> dict:
    entorno = os.environ if entorno is None else entorno
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    version, historico_desde, tickers = conector.cargar_tickers(entorno)
    universo = Universo(version, historico_desde, tuple(tickers), ())
    pet = interpretar(evento, universo, reloj(), ("sec",))
    escritor = escritor or EscritorS3(entorno["ESLABON_BUCKET_BRONZE"])
    previo = cargar_estado(escritor, conector.FUENTE, pet.trabajo)
    if previo is not None and previo.get("completo"):
        resumen = {"trabajo": pet.trabajo, "fuente": conector.FUENTE, "completo": True, "detenido_por": None,
                   "peticiones_tanda": 0, "fallidos": previo.get("fallidos", {}), "modo": pet.modo}
        return cerrar(resumen, len(previo.get("fallidos", {})), LOG)
    extras = {"reloj": reloj, "tiempo_restante": tiempo_restante_de(contexto)}
    if dormir is not None:
        extras["dormir"] = dormir
    c = conector.ConectorSec(escritor, conector.cargar_config(entorno), http=http, **extras)
    items: list[dict] = []
    if previo is None:  # el plan se fija una vez; reanudar no gasta la petición del mapa
        desde = pet.desde
        if pet.modo == "diario":
            desde = pet.desde - dt.timedelta(days=conector.DIAS_ATRAS_DIARIO)
        items = conector.planear(pet.simbolos or tickers, c.mapa_tickers(), modo=pet.modo, desde=desde, hasta=pet.hasta)
    resumen = c.correr(pet.trabajo, items)
    resumen.update({"modo": pet.modo, "universo_version": version})
    resultado = cerrar(resumen, len((previo or {}).get("fallidos", {})), LOG)
    if resumen.get("detenido_por") == "limitado_429":
        raise FallaConector(f"SEC limitó o bloqueó la tanda (429/403); ver manifiestos .error.json: {pet.trabajo}")
    return resultado


def handler(evento, contexto):
    return ejecutar(evento, contexto)
