"""Handler de Lambda del transformador a silver (`eslabon-silver-transformador`).

Variables de entorno: `ESLABON_BUCKET_BRONZE` (solo lectura), `ESLABON_BUCKET_SILVER` (escritura en `silver/`).
Evento (opcional): `{"reconstruir": true}` para regenerar todo desde bronze, o `{"desde": "AAAA-MM-DD"}`;
`{"tablas": ["precios"]}` (o `macro`, `banxico`, `identidad`, `sec`) para correr solo una parte (por omisión, todas).

- precios: `barras_diarias` y `acciones_corporativas` (Alpaca, Tiingo) — `silver.transformar`; más las correcciones
  manuales (`acciones_corporativas/fuente=manual`, `barras_dudosas`) si existe `silver/_config/correcciones_precios.json`
  (copia de `config/correcciones_precios.json`; ver `silver.correcciones`).
- macro: `macro_diaria` (FRED/ALFRED, point-in-time) — `silver.macro`.
- banxico: FIX en `macro_diaria` (series SF43718 y SF60653) — `silver.banxico`.
- identidad: `identidad_valores` (OpenFIGI con `valid_from`) — `silver.identidad`.
- sec: `sec_filings`, `sec_hechos_xbrl`, `sec_form4` — `silver.sec`. Va al final y vigila el tiempo de la Lambda: si queda
  `sec.pendientes`, se invoca otra vez con `{"tablas":["sec"]}` (mismo evento si es reconstrucción).

Si algún crudo no pasó la verificación de sha256 o no se pudo parsear, termina con excepción **después** de escribir
lo bueno y el reporte de calidad (`silver/_calidad/...`): así la alarma de errores avisa.
"""

from __future__ import annotations

import json
import logging
import os

from eslabon.conectores.comun.lambda_util import tiempo_restante_de
from eslabon.escritores import EscritorS3
from eslabon.silver.almacen import AlmacenS3
from eslabon.silver.banxico import transformar_banxico
from eslabon.silver.calendario import CalendarioXNYS
from eslabon.silver.identidad import transformar_identidad
from eslabon.silver.macro import transformar_macro
from eslabon.silver.sec import transformar_sec
from eslabon.silver.transformar import transformar

logging.getLogger("eslabon").setLevel(logging.INFO)
TABLAS = ("precios", "macro", "banxico", "identidad", "sec")


class FallaSilver(Exception):
    """Hubo objetos de bronze que no entraron a silver (ver el reporte de calidad)."""


def ejecutar(evento, contexto, *, bronze=None, almacen=None, calendario=None, reloj=None) -> dict:
    evento = evento if isinstance(evento, dict) else {}
    tablas = tuple(evento.get("tablas") or TABLAS)
    if set(tablas) - set(TABLAS):
        raise ValueError(f"tablas desconocidas: {sorted(set(tablas) - set(TABLAS))}")
    bronze = bronze or EscritorS3(os.environ["ESLABON_BUCKET_BRONZE"])
    almacen = almacen or AlmacenS3(os.environ["ESLABON_BUCKET_SILVER"])
    reconstruir, desde = bool(evento.get("reconstruir")), evento.get("desde")
    corto: dict = {"errores": []}
    if "precios" in tablas:
        calendario = calendario or CalendarioXNYS()
        resumen = transformar(bronze, almacen, calendario, reloj=reloj, reconstruir=reconstruir, desde=desde)
        corto.update({k: resumen[k] for k in ("manifiestos_procesados", "rechazos", "tickers_con_huecos")})
        corto["errores"] += resumen["errores"]
        corto["particiones"] = len(resumen["particiones"])
        corto["anios_fuente_unica"] = resumen["cobertura_fuentes"]["anios_fuente_unica"]
        rc = resumen["correcciones"]
        corto["correcciones"] = {k: rc.get(k) for k in ("cargadas", "splits_manuales", "barras_dudosas")}
        if rc.get("dudosas_sin_barra"):  # corrección mal capturada: que suene la alarma
            corto["errores"].append({"correcciones": "barra dudosa inexistente", "detalle": rc["dudosas_sin_barra"]})
    if "macro" in tablas:
        macro = transformar_macro(bronze, almacen, reloj=reloj, reconstruir=reconstruir, desde=desde)
        corto["macro"] = {"manifiestos_procesados": macro["manifiestos_procesados"], "series": len(macro["series"]),
                          "series_con_revisiones": macro["series_con_revisiones"], "imposibles": macro["imposibles"]}
        corto["errores"] += macro["errores"]
    if "banxico" in tablas:
        bmx = transformar_banxico(bronze, almacen, reloj=reloj, reconstruir=reconstruir, desde=desde)
        corto["banxico"] = {k: bmx[k] for k in ("manifiestos_procesados", "imposibles", "revisiones")}
        corto["errores"] += bmx["errores"]
    if "identidad" in tablas:
        ide = transformar_identidad(bronze, almacen, reloj=reloj, reconstruir=reconstruir, desde=desde)
        corto["identidad"] = {k: ide[k] for k in ("manifiestos_procesados", "tickers_vigentes", "sin_mapeo", "cambios")}
        corto["errores"] += ide["errores"]
    if "sec" in tablas:
        sec = transformar_sec(bronze, almacen, reloj=reloj, reconstruir=reconstruir, desde=desde,
                              tiempo_restante=tiempo_restante_de(contexto))
        corto["sec"] = {k: sec[k] for k in ("manifiestos_procesados", "pendientes", "form4_presentado_antes_de_operar")}
        corto["errores"] += sec["errores"]
    if corto["errores"]:
        raise FallaSilver(json.dumps(corto, ensure_ascii=False, default=str))
    return corto


def handler(evento, contexto):
    return ejecutar(evento, contexto)
