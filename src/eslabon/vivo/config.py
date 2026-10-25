"""Configuración del modo en vivo (`config/vivo.json`), validada al arrancar: tope de símbolos y universo."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
_TICKER = re.compile(r"^[A-Z][A-Z0-9.]{0,9}$")


class ConfigInvalida(ValueError):
    pass


@dataclass(frozen=True)
class ConfigVivo:
    feed: str
    url_stream: str
    url_stream_prueba: str
    simbolo_prueba: str
    url_snapshots: str
    limite: int
    canales: tuple[str, ...]
    seg_snapshot: float
    ms_lote: int
    host: str
    puerto: int
    puerto_front: int
    stream: tuple[str, ...]
    universo: tuple[str, ...] = field(default_factory=tuple)

    @property
    def rest(self) -> tuple[str, ...]:
        """Tickers del universo que no van por WebSocket: se leen por snapshot REST."""
        return tuple(t for t in self.universo if t not in self.stream)

    @property
    def origenes(self) -> frozenset[str]:
        """Únicos `Origin` aceptados: el front de Vite (dev y preview) en 127.0.0.1/localhost."""
        puertos = (self.puerto_front, self.puerto_front + 1)
        return frozenset(f"http://{h}:{p}" for h in ("127.0.0.1", "localhost") for p in puertos)

    @property
    def hosts(self) -> frozenset[str]:
        return frozenset(f"{h}:{self.puerto}" for h in ("127.0.0.1", "localhost"))


def leer_universo(raiz: Path = RAIZ) -> tuple[str, ...]:
    d = json.loads((raiz / "config" / "universo_etapa1.json").read_text(encoding="utf-8"))
    return tuple(x["ticker"] for g in ("etf_referencia", "nucleo_p0") for x in d["grupos"][g])


def validar(datos: dict, universo: tuple[str, ...]) -> ConfigVivo:
    stream = tuple(str(s).strip().upper() for s in datos["stream"])
    limite = int(datos["limite_simbolos_stream"])
    if len(stream) > limite:
        raise ConfigInvalida(f"config/vivo.json: {len(stream)} símbolos en stream y el plan permite {limite} (error 405)")
    if len(set(stream)) != len(stream):
        raise ConfigInvalida("config/vivo.json: símbolos repetidos en stream")
    malos = [s for s in stream if not _TICKER.match(s)]
    if malos:
        raise ConfigInvalida(f"config/vivo.json: tickers inválidos {malos}")
    if universo:
        fuera = [s for s in stream if s not in universo]
        if fuera:
            raise ConfigInvalida(f"config/vivo.json: fuera del universo de la etapa 1: {fuera}")
    r = datos["relay"]
    if r["host"] != "127.0.0.1":
        raise ConfigInvalida("el relay solo escucha en 127.0.0.1 (nunca 0.0.0.0)")
    return ConfigVivo(
        feed=datos["feed"], url_stream=datos["url_stream"], url_stream_prueba=datos["url_stream_prueba"],
        simbolo_prueba=datos["simbolo_prueba"], url_snapshots=datos["url_snapshots"], limite=limite,
        canales=tuple(datos["canales"]), seg_snapshot=float(datos["segundos_snapshot"]), ms_lote=int(datos["ms_lote"]),
        host=r["host"], puerto=int(r["puerto"]), puerto_front=int(r["puerto_front"]), stream=stream, universo=universo,
    )


def cargar(raiz: Path = RAIZ) -> ConfigVivo:
    datos = json.loads((raiz / "config" / "vivo.json").read_text(encoding="utf-8"))
    return validar(datos, leer_universo(raiz))
