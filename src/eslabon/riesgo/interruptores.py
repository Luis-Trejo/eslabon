"""Kill switch (archivo o variable de entorno) y señal del interruptor de burbuja H-IA5."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

import pandas as pd

ARCHIVO_KILL = "KILL"
VARIABLE_KILL = "RADAR_KILL"


def kill_switch_activo(
    carpeta_estado: str | Path | None = None,
    entorno: Mapping[str, str] | None = None,
    bandera_externa: bool = False,
) -> tuple[bool, list[str]]:
    """Activo si existe `<carpeta>/KILL`, si `RADAR_KILL=1` o si llegó la bandera externa (Telegram/DynamoDB)."""
    entorno = os.environ if entorno is None else entorno
    motivos: list[str] = []
    if carpeta_estado is not None and (Path(carpeta_estado) / ARCHIVO_KILL).exists():
        motivos.append(f"existe el archivo {ARCHIVO_KILL} en {carpeta_estado}")
    if str(entorno.get(VARIABLE_KILL, "")).strip() == "1":
        motivos.append(f"la variable {VARIABLE_KILL}=1")
    if bandera_externa:
        motivos.append("bandera externa (Telegram/estado vivo)")
    return bool(motivos), motivos


def senal_burbuja(
    precios: pd.Series,
    precios_mercado: pd.Series | None = None,
    umbral: float = 1.0,
    sesiones_ventana: int = 504,
) -> bool:
    """Regla base de Greenwood-Shleifer-You (2019): retorno a 2 años > 100 %, bruto y neto de mercado.

    Solo la condición de retorno; aceleración, volatilidad y emisión quedan pendientes de la validación de H-IA5.
    Sin historia suficiente devuelve True (conservador: el tope por tema baja).
    """
    precios = precios.dropna()
    if len(precios) <= sesiones_ventana:
        return True
    bruto = precios.iloc[-1] / precios.iloc[-1 - sesiones_ventana] - 1
    if bruto <= umbral:
        return False
    if precios_mercado is None:
        return True
    mercado = precios_mercado.dropna()
    if len(mercado) <= sesiones_ventana:
        return True
    neto = bruto - (mercado.iloc[-1] / mercado.iloc[-1 - sesiones_ventana] - 1)
    return bool(neto > umbral)
