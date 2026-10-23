"""Utilidades compartidas por los handlers de Lambda de los conectores."""

from __future__ import annotations

import json
import logging


class FallaConector(Exception):
    """La tanda dejó items nuevos en `fallidos` (ver manifiestos .error.json). Dispara la alarma de errores."""


def tiempo_restante_de(contexto):
    if contexto is not None and hasattr(contexto, "get_remaining_time_in_millis"):
        return lambda: contexto.get_remaining_time_in_millis() / 1000
    return None


def cerrar(resumen: dict, fallidos_antes: int, nombre_log: str) -> dict:
    """Registra el resumen y lanza FallaConector si esta tanda agregó fallidos."""
    logging.getLogger(nombre_log).info("resumen %s", json.dumps(resumen, ensure_ascii=False))
    if len(resumen.get("fallidos", {})) > fallidos_antes:
        raise FallaConector(json.dumps(resumen, ensure_ascii=False))
    return resumen
