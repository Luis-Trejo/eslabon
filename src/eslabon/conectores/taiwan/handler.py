"""Handler de Lambda del archivador de Taiwán.

Lo dispara EventBridge Scheduler a las 08:00 y 20:00 (America/Mexico_City). Variables de entorno:

    ESLABON_BUCKET_BRONZE   bucket de bronze (obligatoria)

Evento (opcional): `{"fuentes": ["twse_t187ap05_L", ...]}` para correr un subconjunto. Cualquier
otro campo se ignora. Si alguna fuente falla, la función termina con excepción **después** de
escribir todos los manifiestos: así la métrica `Errors` de Lambda dispara la alarma, y el
reintento es seguro porque el archivador es idempotente.
"""

from __future__ import annotations

import json
import logging
import os

from eslabon.conectores.taiwan import archivador
from eslabon.escritores import Escritor, EscritorS3

logging.getLogger("eslabon").setLevel(logging.INFO)


class FallaArchivador(Exception):
    """Al menos una fuente no se pudo archivar (ver manifiestos `.error.json`)."""


def fuentes_del_evento(evento) -> dict[str, archivador.Fuente]:
    pedidas = evento.get("fuentes") if isinstance(evento, dict) else None
    if not pedidas:
        return dict(archivador.FUENTES)
    if not isinstance(pedidas, list) or not all(isinstance(x, str) for x in pedidas):
        raise ValueError("'fuentes' debe ser una lista de identificadores")
    desconocidas = sorted(set(pedidas) - set(archivador.FUENTES))
    if desconocidas:
        raise ValueError(f"fuentes desconocidas: {desconocidas}")
    return {k: archivador.FUENTES[k] for k in pedidas}


def ejecutar(evento, contexto, escritor: Escritor | None = None, **inyectables) -> dict:
    """Lógica del handler con dependencias inyectables (escritor, leer, reloj, dormir)."""
    fuentes = fuentes_del_evento(evento)
    if escritor is None:
        escritor = EscritorS3(os.environ["ESLABON_BUCKET_BRONZE"])
    tiempo_restante = None
    if contexto is not None and hasattr(contexto, "get_remaining_time_in_millis"):
        tiempo_restante = lambda: contexto.get_remaining_time_in_millis() / 1000  # noqa: E731
    resumen = archivador.correr(escritor, fuentes, tiempo_restante=tiempo_restante, **inyectables)
    # Resumen corto para el log y la respuesta (sin contenido descargado).
    corto = {
        "fuentes": resumen["fuentes"],
        "fallas": resumen["fallas"],
        "detalle": [
            {k: r[k] for k in ("id_fuente", "filas", "cambio_vs_anterior", "archivo", "reutilizado", "error")}
            for r in resumen["registros"]
        ],
    }
    logging.getLogger("eslabon.taiwan").info("resumen %s", json.dumps(corto, ensure_ascii=False))
    if resumen["fallas"]:
        raise FallaArchivador(json.dumps(corto, ensure_ascii=False))
    return corto


def handler(evento, contexto):
    return ejecutar(evento, contexto)
