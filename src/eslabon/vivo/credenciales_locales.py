"""Credenciales de datos de mercado para procesos locales (relay, pruebas), siempre vía `conectores.comun.credenciales`.

Orden: variables de entorno (`ESLABON_ALPACA_KEY_ID`/`APCA_API_KEY_ID` y su secreto) si están en la sesión; si no,
SSM `/eslabon/lab/alpaca/*` con el perfil `default` de la CLI de AWS (cuenta 881953411486, us-east-1). El `.venv`
no trae boto3, así que el cliente SSM es un adaptador mínimo sobre la CLI que expone `get_parameters` (la misma firma
que usa `credenciales._desde_ssm`). Regla dura 2: nada de esto se imprime, se registra ni se escribe en archivos; los
errores solo llevan nombres.
"""

from __future__ import annotations

import json
import os
import subprocess
from typing import Mapping

from eslabon.conectores.comun import credenciales

PERFIL = "default"
REGION = "us-east-1"
PREFIJO = "/eslabon/lab"


class SsmCli:
    """`get_parameters` de SSM con la CLI de AWS (perfil default). La salida vive solo en memoria."""

    def __init__(self, perfil: str = PERFIL, region: str = REGION, ejecutar=subprocess.run):
        self.perfil, self.region, self._ejecutar = perfil, region, ejecutar

    def get_parameters(self, Names: list[str], WithDecryption: bool = True) -> dict:  # noqa: N803 (firma de boto3)
        cmd = ["aws", "--profile", self.perfil, "--region", self.region, "ssm", "get-parameters", "--names", *Names,
               "--output", "json"]
        if WithDecryption:
            cmd.append("--with-decryption")
        r = self._ejecutar(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            # stderr de la CLI no trae valores, pero tampoco se propaga: solo el código.
            raise RuntimeError(f"aws ssm get-parameters salió con código {r.returncode}")
        return json.loads(r.stdout)


def credenciales_alpaca(entorno: Mapping[str, str] | None = None, cliente_ssm=None) -> credenciales.Secretos:
    """{key_id, secret} de Alpaca (datos de mercado). Lanza SinCredenciales con nombres si falta algo."""
    entorno = dict(os.environ if entorno is None else entorno)
    en_sesion = any(str(entorno.get(v, "")).strip() for c in credenciales.ALPACA[:1] for v in c.variables)
    if not en_sesion:
        entorno.setdefault("ESLABON_SSM_PREFIJO", PREFIJO)
    return credenciales.obtener(credenciales.ALPACA, "alpaca", entorno=entorno, cliente_ssm=cliente_ssm or SsmCli())
