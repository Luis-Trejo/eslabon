"""Registro de intentos (append-only) para contar N por familia: sin N real no hay DSR ni PBO honestos.

Dos modos (mismo API):

- **Local** (`RegistroIntentos(ruta)`): un JSONL que solo crece. Para pruebas y exploración en la PC.
- **Bronze** (`RegistroIntentos(escritor=..., prefijo="registry/intentos/")` o
  `RegistroIntentos.desde_destino("s3://eslabon-bronze-881953411486/registry/intentos/")`): **un objeto por corrida**,
  escrito una sola vez con `PUT If-None-Match: *` y checksum SHA-256 (el bucket tiene Object Lock; ver
  `eslabon.escritores.EscritorS3`). Nunca se reescribe ni se borra nada. Llave:

      registry/intentos/familia=<familia>/fecha=AAAA-MM-DD/<HHMMSS>Z_<hash12>.json

  Cierra el hueco H-2 de `docs/PERSISTENCIA.md`: perder el conteo de intentos invalida el Deflated Sharpe.

Cada registro lleva: fecha, familia, hipótesis, hash de configuración, configuración, datos (snapshot o rango de
datos usados), commit de git, semilla, métricas y notas. `reconstruir_conteo_por_familia` rehace el N leyendo el
prefijo (es lo que debe usarse antes de calcular un DSR).

La variable `ESLABON_REGISTRO_INTENTOS` (ruta local o `s3://bucket/prefijo/`) elige el destino con `desde_entorno()`.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import numpy as np

PREFIJO_REGISTRO = "registry/intentos/"
VARIABLE_DESTINO = "ESLABON_REGISTRO_INTENTOS"
_SEGURO = re.compile(r"[^A-Za-z0-9_.\-]")


def hash_configuracion(configuracion: Mapping[str, Any]) -> str:
    """SHA-256 del JSON canónico (llaves ordenadas): la misma configuración da el mismo hash."""
    texto = json.dumps(configuracion, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def commit_git(directorio: str | Path | None = None) -> str | None:
    """Commit actual (con `-sucio` si hay cambios sin commit). None si no hay git (p. ej. en Lambda)."""
    raiz = Path(directorio) if directorio else Path(__file__).resolve().parents[3]
    try:
        sha = subprocess.run(["git", "-C", str(raiz), "rev-parse", "HEAD"], capture_output=True, text=True,
                             timeout=10, check=True).stdout.strip()
        sucio = subprocess.run(["git", "-C", str(raiz), "status", "--porcelain", "--untracked-files=no"],
                               capture_output=True, text=True, timeout=10, check=True).stdout.strip()
        return f"{sha}-sucio" if sucio else sha
    except Exception:
        return None


def _segmento(texto: str) -> str:
    return _SEGURO.sub("_", texto)[:80] or "_"


def _llave(prefijo: str, fila: Mapping[str, Any]) -> str:
    fecha = datetime.fromisoformat(fila["fecha"]).astimezone(timezone.utc)
    return (f"{prefijo}familia={_segmento(fila['familia'])}/fecha={fecha:%Y-%m-%d}/"
            f"{fecha:%H%M%S}Z_{fila['hash'][:12]}.json")


def leer_prefijo(escritor, prefijo: str = PREFIJO_REGISTRO) -> list[dict[str, Any]]:
    """Todos los registros de un prefijo de bronze (orden de llave = familia, fecha, hora)."""
    filas = []
    for llave in escritor.listar(prefijo):
        if not llave.endswith(".json"):
            continue
        crudo = escritor.leer(llave)
        try:
            filas.append(json.loads(crudo.decode("utf-8")))
        except (AttributeError, json.JSONDecodeError) as exc:
            raise ValueError(f"{llave}: registro corrupto") from exc
    return filas


def _contar_por_familia(filas: list[dict[str, Any]], unicos: bool) -> dict[str, int]:
    if unicos:
        return dict(sorted(Counter(f for f, _ in {(x["familia"], x["hash"]) for x in filas}).items()))
    return dict(sorted(Counter(x["familia"] for x in filas).items()))


def reconstruir_conteo_por_familia(escritor, prefijo: str = PREFIJO_REGISTRO, unicos: bool = True) -> dict[str, int]:
    """N por familia leyendo el prefijo de bronze. Con `unicos`, re-correr la misma configuración no suma."""
    return _contar_por_familia(leer_prefijo(escritor, prefijo), unicos)


class RegistroIntentos:
    """Registro append-only. Local (JSONL) o bronze (un objeto por corrida). Nunca se reescribe."""

    def __init__(self, ruta: str | Path | None = None, *, escritor=None, prefijo: str = PREFIJO_REGISTRO):
        if (ruta is None) == (escritor is None):
            raise ValueError("usa exactamente uno: `ruta` (JSONL local) o `escritor` (bronze)")
        self.ruta = Path(ruta) if ruta is not None else None
        self.escritor = escritor
        self.prefijo = prefijo if prefijo.endswith("/") else prefijo + "/"

    @classmethod
    def desde_destino(cls, destino: str, cliente_s3=None) -> "RegistroIntentos":
        """`s3://bucket/prefijo/` (bronze) o ruta local de un JSONL."""
        if destino.startswith("s3://"):
            from eslabon.escritores import EscritorS3

            bucket, _, prefijo = destino[len("s3://"):].partition("/")
            if not bucket or not prefijo:
                raise ValueError("destino S3 debe ser s3://<bucket>/<prefijo>/")
            return cls(escritor=EscritorS3(bucket, cliente=cliente_s3), prefijo=prefijo)
        return cls(destino)

    @classmethod
    def desde_entorno(cls, entorno: Mapping[str, str] | None = None, por_defecto: str | None = None) -> "RegistroIntentos":
        entorno = os.environ if entorno is None else entorno
        destino = str(entorno.get(VARIABLE_DESTINO, "")).strip() or por_defecto
        if not destino:
            raise ValueError(f"define {VARIABLE_DESTINO} (ruta local o s3://bucket/prefijo/)")
        return cls.desde_destino(destino)

    def registrar(
        self, familia: str, configuracion: Mapping[str, Any], metricas: Mapping[str, Any],
        hipotesis: str | None = None, notas: str = "", fecha: datetime | None = None, *,
        datos: Mapping[str, Any] | None = None, commit: str | None = None, semilla: int | None = None,
    ) -> dict[str, Any]:
        """`datos`: snapshot o rango de datos usados (p. ej. `{"silver": "barras_diarias", "snapshot": ...,
        "inicio": ..., "fin": ...}`). `commit`: si no se da, se toma de git (None fuera de un repo)."""
        if not familia:
            raise ValueError("la familia es obligatoria")
        fila = {
            "fecha": (fecha or datetime.now(timezone.utc)).isoformat(),
            "familia": familia,
            "hipotesis": hipotesis,
            "hash": hash_configuracion(configuracion),
            "configuracion": dict(configuracion),
            "datos": dict(datos) if datos else None,
            "commit": commit if commit is not None else commit_git(),
            "semilla": semilla,
            "metricas": dict(metricas),
            "notas": notas,
        }
        texto = json.dumps(fila, ensure_ascii=False, sort_keys=True, default=str)
        if self.escritor is not None:
            fila["llave"] = self.escritor.escribir_nuevo(_llave(self.prefijo, fila), (texto + "\n").encode("utf-8"),
                                                         tipo_contenido="application/json")
            return fila
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with self.ruta.open("a", encoding="utf-8") as f:
            f.write(texto + "\n")
        return fila

    def leer(self) -> list[dict[str, Any]]:
        if self.escritor is not None:
            return leer_prefijo(self.escritor, self.prefijo)
        if not self.ruta.exists():
            return []
        filas = []
        with self.ruta.open(encoding="utf-8") as f:
            for n, linea in enumerate(f, 1):
                if linea.strip():
                    try:
                        filas.append(json.loads(linea))
                    except json.JSONDecodeError as exc:
                        raise ValueError(f"{self.ruta}: línea {n} corrupta") from exc
        return filas

    def _filtra(self, familia: str | None) -> list[dict[str, Any]]:
        return [f for f in self.leer() if familia is None or f["familia"] == familia]

    def contar(self, familia: str | None = None, unicos: bool = True) -> int:
        """N de intentos (todas las familias si `familia` es None). Re-correr la misma configuración no suma."""
        filas = self._filtra(familia)
        return len({f["hash"] for f in filas}) if unicos else len(filas)

    def contar_por_familia(self, unicos: bool = True) -> dict[str, int]:
        return _contar_por_familia(self.leer(), unicos)

    def sharpes(self, familia: str | None = None, clave: str = "sharpe") -> np.ndarray:
        """Último valor de `clave` por configuración única (para la varianza de los Sharpes en el DSR)."""
        ultimo: dict[str, float] = {}
        for f in sorted(self._filtra(familia), key=lambda x: x["fecha"]):
            v = f["metricas"].get(clave)
            if v is not None:
                ultimo[f["hash"]] = float(v)
        return np.array(list(ultimo.values()), dtype=float)

    def varianza_sharpes(self, familia: str | None = None, clave: str = "sharpe") -> float | None:
        s = self.sharpes(familia, clave)
        return float(np.var(s, ddof=1)) if s.size > 1 else None
