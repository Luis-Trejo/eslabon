"""Handler de Lambda del transformador a silver (`eslabon-silver-transformador`).

Variables de entorno: `ESLABON_BUCKET_BRONZE` (solo lectura), `ESLABON_BUCKET_SILVER` (escritura en `silver/`).
Evento (opcional): `{"reconstruir": true}` para regenerar todo desde bronze, o `{"desde": "AAAA-MM-DD"}`.
Si algún crudo no pasó la verificación de sha256 o no se pudo parsear, termina con excepción **después** de escribir
lo bueno y el reporte de calidad (`silver/_calidad/...`): así la alarma de errores avisa.
"""

from __future__ import annotations

import json
import logging
import os

from eslabon.escritores import EscritorS3
from eslabon.silver.almacen import AlmacenS3
from eslabon.silver.calendario import CalendarioXNYS
from eslabon.silver.transformar import transformar

logging.getLogger("eslabon").setLevel(logging.INFO)


class FallaSilver(Exception):
    """Hubo objetos de bronze que no entraron a silver (ver el reporte de calidad)."""


def ejecutar(evento, contexto, *, bronze=None, almacen=None, calendario=None, reloj=None) -> dict:
    evento = evento if isinstance(evento, dict) else {}
    bronze = bronze or EscritorS3(os.environ["ESLABON_BUCKET_BRONZE"])
    almacen = almacen or AlmacenS3(os.environ["ESLABON_BUCKET_SILVER"])
    calendario = calendario or CalendarioXNYS()
    resumen = transformar(bronze, almacen, calendario, reloj=reloj, reconstruir=bool(evento.get("reconstruir")),
                          desde=evento.get("desde"))
    corto = {k: resumen[k] for k in ("manifiestos_procesados", "rechazos", "tickers_con_huecos", "errores")}
    corto["particiones"] = len(resumen["particiones"])
    if resumen["errores"]:
        raise FallaSilver(json.dumps(corto, ensure_ascii=False, default=str))
    return corto


def handler(evento, contexto):
    return ejecutar(evento, contexto)
