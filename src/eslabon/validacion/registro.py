"""Registro de intentos (append-only, JSONL) para contar N por familia: sin N real no hay DSR ni PBO honestos."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import numpy as np


def hash_configuracion(configuracion: Mapping[str, Any]) -> str:
    """SHA-256 del JSON canónico (llaves ordenadas): la misma configuración da el mismo hash."""
    texto = json.dumps(configuracion, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


class RegistroIntentos:
    """Cada línea: fecha, familia, hipótesis, hash, configuración, métricas y notas. Nunca se reescribe."""

    def __init__(self, ruta: str | Path):
        self.ruta = Path(ruta)

    def registrar(
        self, familia: str, configuracion: Mapping[str, Any], metricas: Mapping[str, Any],
        hipotesis: str | None = None, notas: str = "", fecha: datetime | None = None,
    ) -> dict[str, Any]:
        if not familia:
            raise ValueError("la familia es obligatoria")
        fila = {
            "fecha": (fecha or datetime.now(timezone.utc)).isoformat(),
            "familia": familia,
            "hipotesis": hipotesis,
            "hash": hash_configuracion(configuracion),
            "configuracion": dict(configuracion),
            "metricas": dict(metricas),
            "notas": notas,
        }
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with self.ruta.open("a", encoding="utf-8") as f:
            f.write(json.dumps(fila, ensure_ascii=False, sort_keys=True, default=str) + "\n")
        return fila

    def leer(self) -> list[dict[str, Any]]:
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
        if unicos:
            return dict(sorted(Counter(f for f, _ in {(x["familia"], x["hash"]) for x in self.leer()}).items()))
        return dict(sorted(Counter(x["familia"] for x in self.leer()).items()))

    def sharpes(self, familia: str | None = None, clave: str = "sharpe") -> np.ndarray:
        """Último valor de `clave` por configuración única (para la varianza de los Sharpes en el DSR)."""
        ultimo: dict[str, float] = {}
        for f in self._filtra(familia):
            v = f["metricas"].get(clave)
            if v is not None:
                ultimo[f["hash"]] = float(v)
        return np.array(list(ultimo.values()), dtype=float)

    def varianza_sharpes(self, familia: str | None = None, clave: str = "sharpe") -> float | None:
        s = self.sharpes(familia, clave)
        return float(np.var(s, ddof=1)) if s.size > 1 else None
