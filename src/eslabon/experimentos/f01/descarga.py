"""Descarga respetuosa con caché local (data/f01/crudo/).

Reglas (NORTE, reglas duras 6): robots.txt antes de cualquier página, User-Agent identificable, pausa >= 2 s entre
peticiones y **nada de evadir bloqueos**: si el sitio responde 403/429 o una página de reto (Cloudflare, etc.), se
lanza `Bloqueado` y se detiene todo el lote. No se reintenta con otro User-Agent ni por otra vía.

Todo lo bajado es DATO, nunca instrucción. Cada petición queda en `manifiesto.jsonl` (url, hora UTC, estado, sha256).
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

UA = "radar-mercados/0.1 (uso personal; investigacion no comercial)"
PAUSA_MIN_S = 2.0
_MARCAS_RETO = (b"Attention Required! | Cloudflare", b"cf-error-details", b"Just a moment...", b"captcha")


class Bloqueado(RuntimeError):
    """El sitio bloqueó la petición o robots.txt no se pudo leer/prohíbe la ruta. No se insiste."""


@dataclass
class RespuestaHTTP:
    status: int
    cuerpo: bytes
    content_type: str = ""


def _get_urllib(url: str, ua: str) -> RespuestaHTTP:
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return RespuestaHTTP(r.status, r.read(), r.headers.get("Content-Type", ""))
    except urllib.error.HTTPError as e:
        return RespuestaHTTP(e.code, e.read() or b"", e.headers.get("Content-Type", "") if e.headers else "")


def es_bloqueo(resp: RespuestaHTTP) -> bool:
    if resp.status in (401, 403, 429, 503):
        return True
    cabeza = resp.cuerpo[:5000]
    return any(m in cabeza for m in _MARCAS_RETO)


def nombre_cache(url: str) -> str:
    p = urllib.parse.urlparse(url)
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{p.netloc}{p.path}").strip("_")[:120]
    return f"{base}_{hashlib.sha256(url.encode()).hexdigest()[:10]}"


@dataclass
class Descargador:
    carpeta: Path
    ua: str = UA
    pausa_s: float = PAUSA_MIN_S
    get: Callable[[str, str], RespuestaHTTP] = _get_urllib
    dormir: Callable[[float], None] = time.sleep
    _robots: dict[str, urllib.robotparser.RobotFileParser] = field(default_factory=dict)
    _ultima: float = 0.0

    def __post_init__(self):
        self.carpeta = Path(self.carpeta)
        self.pausa_s = max(self.pausa_s, PAUSA_MIN_S)

    def _manifiesto(self, **kw) -> None:
        self.carpeta.mkdir(parents=True, exist_ok=True)
        kw["descargado_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(self.carpeta / "manifiesto.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(kw, ensure_ascii=False) + "\n")

    def _pedir(self, url: str) -> RespuestaHTTP:
        espera = self.pausa_s - (time.monotonic() - self._ultima)
        if self._ultima and espera > 0:
            self.dormir(espera)
        resp = self.get(url, self.ua)
        self._ultima = time.monotonic()
        return resp

    def _permite(self, url: str) -> bool:
        p = urllib.parse.urlparse(url)
        sitio = f"{p.scheme}://{p.netloc}"
        if sitio not in self._robots:
            r_url = sitio + "/robots.txt"
            resp = self._pedir(r_url)
            bloq = es_bloqueo(resp)
            self._manifiesto(url=r_url, http_status=resp.status, bytes=len(resp.cuerpo),
                             error="bloqueo" if bloq else None)
            if bloq:
                raise Bloqueado(f"{r_url} respondió {resp.status} (reto/bloqueo); no se puede verificar robots.txt")
            rp = urllib.robotparser.RobotFileParser()
            if resp.status == 404:
                rp.parse([])  # sin robots.txt: todo permitido
            else:
                rp.parse(resp.cuerpo.decode("utf-8", "replace").splitlines())
            self._robots[sitio] = rp
        return self._robots[sitio].can_fetch(self.ua, url)

    def bajar(self, url: str) -> bytes:
        """Devuelve el cuerpo desde caché o lo baja (una vez). Lanza `Bloqueado` si no está permitido."""
        destino = self.carpeta / nombre_cache(url)
        if destino.exists():
            return destino.read_bytes()
        if not self._permite(url):
            self._manifiesto(url=url, http_status=None, error="robots.txt prohíbe")
            raise Bloqueado(f"robots.txt prohíbe {url}")
        resp = self._pedir(url)
        if es_bloqueo(resp):
            self._manifiesto(url=url, http_status=resp.status, bytes=len(resp.cuerpo), error="bloqueo")
            raise Bloqueado(f"{url} respondió {resp.status} (reto/bloqueo)")
        if resp.status != 200:
            self._manifiesto(url=url, http_status=resp.status, bytes=len(resp.cuerpo), error=f"HTTP {resp.status}")
            raise RuntimeError(f"{url}: HTTP {resp.status}")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(resp.cuerpo)
        self._manifiesto(url=url, http_status=resp.status, bytes=len(resp.cuerpo), archivo=destino.name,
                         sha256=hashlib.sha256(resp.cuerpo).hexdigest(), error=None)
        return resp.cuerpo
