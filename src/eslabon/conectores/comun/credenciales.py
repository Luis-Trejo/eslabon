"""Credenciales de las fuentes: SSM Parameter Store (SecureString) en la nube, variables de entorno en local.

Regla dura 2: las credenciales solo viven en SSM o en variables de entorno; nunca en archivos, git, logs ni
impresas. Este módulo nunca registra ni incluye valores en mensajes de error: solo nombres.

Orden de búsqueda:
1. Si existe la variable `ESLABON_SSM_PREFIJO` (la pone Terraform en las Lambdas, p. ej. `/eslabon/lab`), se leen
   los parámetros `<prefijo>/<ruta>` con `WithDecryption=True`. Kike los crea a mano con `aws ssm put-parameter`.
2. Si no, variables de entorno: primero el nombre `ESLABON_*` y luego los alias estándar de cada SDK
   (`APCA_API_KEY_ID`, `APCA_API_SECRET_KEY`, `TIINGO_API_KEY`, `FRED_API_KEY`, `BANXICO_TOKEN`, `OPENFIGI_API_KEY`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


class SinCredenciales(RuntimeError):
    """Falta una credencial. El mensaje dice cuál (nombres), nunca su valor."""


@dataclass(frozen=True)
class Credencial:
    """Una credencial lógica: dónde buscarla en SSM y en el entorno."""

    nombre: str  # nombre lógico (clave del diccionario resultante)
    ruta_ssm: str  # relativa al prefijo, p. ej. "alpaca/key_id"
    variables: tuple[str, ...]  # variable principal ESLABON_* y alias estándar, en orden


ALPACA = (
    Credencial("key_id", "alpaca/key_id", ("ESLABON_ALPACA_KEY_ID", "APCA_API_KEY_ID")),
    Credencial("secret", "alpaca/secret", ("ESLABON_ALPACA_SECRET", "APCA_API_SECRET_KEY")),
)
TIINGO = (Credencial("token", "tiingo/token", ("ESLABON_TIINGO_TOKEN", "TIINGO_API_KEY")),)
FRED = (Credencial("api_key", "fred/api_key", ("ESLABON_FRED_API_KEY", "FRED_API_KEY")),)
BANXICO = (Credencial("token", "banxico/token", ("ESLABON_BANXICO_TOKEN", "BANXICO_TOKEN")),)
OPENFIGI = (Credencial("api_key", "openfigi/api_key", ("ESLABON_OPENFIGI_API_KEY", "OPENFIGI_API_KEY")),)


class Secretos(dict):
    """Diccionario que nunca muestra sus valores (ni en repr ni en logs accidentales)."""

    def __repr__(self) -> str:
        return "Secretos(" + ", ".join(f"{k}=***" for k in self) + ")"

    __str__ = __repr__


def _desde_entorno(credenciales: tuple[Credencial, ...], fuente: str, entorno: Mapping[str, str]) -> Secretos:
    valores = Secretos()
    faltan = []
    for c in credenciales:
        valor = next((str(entorno[v]).strip() for v in c.variables if str(entorno.get(v, "")).strip()), None)
        if valor is None:
            faltan.append(" o ".join(c.variables))
        else:
            valores[c.nombre] = valor
    if faltan:
        raise SinCredenciales(
            f"{fuente}: faltan las variables de entorno {'; '.join(faltan)}. "
            "Ponlas en la sesión o en SSM Parameter Store; nunca en archivos ni en git."
        )
    return valores


def _desde_ssm(credenciales: tuple[Credencial, ...], fuente: str, prefijo: str, cliente_ssm) -> Secretos:
    if cliente_ssm is None:
        import boto3  # perezoso: viene en el runtime de Lambda

        cliente_ssm = boto3.client("ssm")
    nombres = {f"{prefijo.rstrip('/')}/{c.ruta_ssm}": c for c in credenciales}
    try:
        resp = cliente_ssm.get_parameters(Names=list(nombres), WithDecryption=True)
    except Exception as e:  # sin el valor: solo el tipo de error
        raise SinCredenciales(f"{fuente}: no se pudieron leer los parámetros SSM {sorted(nombres)} ({type(e).__name__})") from None
    valores = Secretos()
    for p in resp.get("Parameters", []):
        c = nombres.get(p.get("Name"))
        if c is not None and str(p.get("Value", "")).strip():
            valores[c.nombre] = str(p["Value"]).strip()
    faltan = sorted(n for n, c in nombres.items() if c.nombre not in valores)
    if faltan:
        raise SinCredenciales(
            f"{fuente}: faltan los parámetros SSM {faltan}. Créalos como SecureString con "
            "`aws ssm put-parameter --type SecureString` (ver infra/README.md, etapa 1)."
        )
    return valores


def obtener(
    credenciales: tuple[Credencial, ...],
    fuente: str,
    entorno: Mapping[str, str] | None = None,
    cliente_ssm=None,
) -> Secretos:
    """Regresa {nombre_lógico: valor}. Lanza SinCredenciales (solo con nombres) si falta algo."""
    entorno = os.environ if entorno is None else entorno
    prefijo = str(entorno.get("ESLABON_SSM_PREFIJO", "")).strip()
    if prefijo:
        return _desde_ssm(credenciales, fuente, prefijo, cliente_ssm)
    return _desde_entorno(credenciales, fuente, entorno)
