"""Carga diaria de Tiingo desde la PC de Kike (respaldo mientras Cloudflare de Tiingo bloquea la IP de AWS Lambda, L-027).

Usa el mismo handler que la Lambda, la misma llave (SSM `/eslabon/lab/tiingo/token`, nunca se imprime), la misma cuota
guardada en bronze y escribe al mismo bucket de bronze con el perfil AWS `default`. Uso normal de la API con nuestra
llave; no rota IPs ni usa proxies.

Uso: .venv\\Scripts\\python.exe scripts\\tiingo_local.py            (diario: últimos ~10 días)
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

os.environ.setdefault("AWS_PROFILE", "default")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("ESLABON_BUCKET_BRONZE", "eslabon-bronze-881953411486")
os.environ.setdefault("ESLABON_SSM_PREFIJO", "/eslabon/lab")

from eslabon.conectores.tiingo import handler  # noqa: E402

if __name__ == "__main__":
    evento = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"modo": "diario", "origen": "pc-kike"}
    resultado = handler.handler(evento, None)
    print(json.dumps({k: resultado.get(k) for k in ("trabajo", "completo", "hechos", "pendientes", "detenido_por")}))
    print("fallidos:", len(resultado.get("fallidos") or {}))
