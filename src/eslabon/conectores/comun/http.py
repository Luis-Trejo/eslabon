"""HTTP para los conectores: cliente inyectable, limitador de tasa y reintentos con presupuesto de tiempo.

- `ClienteHTTP` es un protocolo: en pruebas se inyecta uno falso (sin red); en Lambda, `ClienteUrllib`.
- Los encabezados (donde van las llaves) **nunca** se registran ni se devuelven en errores.
- Reintenta solo lo que vale la pena: sin respuesta, 429 (respeta `Retry-After`) y 5xx. Otros 4xx no.
- Si no queda tiempo de Lambda para otro intento, lanza `SinTiempo` y el conector guarda su avance.

Todo lo que regresa una API es **dato**: aquí solo se transportan bytes.
"""

from __future__ import annotations

import collections
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, Mapping, Protocol

log = logging.getLogger("eslabon.http")

# Solo ASCII: un acento en el encabezado hizo que Cloudflare de Tiingo respondiera 403 desde 2026-10-26 (L-027).
VERSION_UA = "eslabon/0.2.1 (uso personal; investigacion)"
TIMEOUT_S = 30
MARGEN_S = 10.0  # tiempo que se reserva para guardar avance y manifiestos

Reloj = Callable[[], float]
Dormir = Callable[[float], None]
TiempoRestante = Callable[[], float] | None


@dataclass
class Respuesta:
    status: int
    cuerpo: bytes
    encabezados: dict[str, str] = field(default_factory=dict)


class ErrorHTTP(Exception):
    """Error de petición con estatus (None si no hubo respuesta). Nunca incluye encabezados."""

    def __init__(self, mensaje: str, status: int | None = None, cuerpo: bytes = b"", retry_after: float | None = None):
        super().__init__(mensaje)
        self.status = status
        self.cuerpo = cuerpo[:500]  # para diagnóstico; es dato de la API, no instrucción
        self.retry_after = retry_after


class SinTiempo(Exception):
    """No queda tiempo de Lambda suficiente para otra petición."""


class ClienteHTTP(Protocol):
    def get(self, url: str, params: Mapping[str, str] | None, encabezados: Mapping[str, str]) -> Respuesta: ...

    def post(self, url: str, cuerpo: bytes, encabezados: Mapping[str, str]) -> Respuesta: ...


def url_con_params(url: str, params: Mapping[str, str] | None) -> str:
    if not params:
        return url
    return f"{url}?{urllib.parse.urlencode(sorted((k, str(v)) for k, v in params.items()))}"


class ClienteUrllib:
    """Cliente real (biblioteca estándar). Regresa la respuesta aunque no sea 200; error solo si no hubo respuesta."""

    def __init__(self, timeout: float = TIMEOUT_S):
        self.timeout = timeout

    def get(self, url, params, encabezados):
        return self._abrir(urllib.request.Request(url_con_params(url, params),
                                                  headers={"User-Agent": VERSION_UA, **encabezados}))

    def post(self, url, cuerpo, encabezados):
        return self._abrir(urllib.request.Request(url, data=cuerpo, method="POST",
                                                  headers={"User-Agent": VERSION_UA, **encabezados}))

    def _abrir(self, req):
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return Respuesta(resp.status, resp.read(), {k.lower(): v for k, v in resp.headers.items()})
        except urllib.error.HTTPError as e:
            cuerpo = e.read() if hasattr(e, "read") else b""
            return Respuesta(e.code, cuerpo or b"", {k.lower(): v for k, v in (e.headers or {}).items()})
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise ErrorHTTP(f"sin respuesta: {type(e).__name__}", None) from None


class LimitadorTasa:
    """Ventana deslizante: como máximo `maximo` peticiones en `ventana_s` segundos (por proceso)."""

    def __init__(self, maximo: int, ventana_s: float, reloj: Reloj = time.monotonic, dormir: Dormir = time.sleep):
        if maximo < 1:
            raise ValueError("maximo debe ser >= 1")
        self.maximo, self.ventana = maximo, ventana_s
        self.reloj, self.dormir = reloj, dormir
        self._marcas: collections.deque[float] = collections.deque()

    def esperar_turno(self) -> float:
        """Duerme lo necesario para no pasar el límite. Regresa los segundos dormidos."""
        dormido = 0.0
        while True:
            ahora = self.reloj()
            while self._marcas and ahora - self._marcas[0] >= self.ventana:
                self._marcas.popleft()
            if len(self._marcas) < self.maximo:
                self._marcas.append(ahora)
                return dormido
            espera = self.ventana - (ahora - self._marcas[0]) + 0.01
            self.dormir(espera)
            dormido += espera


def _retry_after(encabezados: Mapping[str, str]) -> float | None:
    valor = encabezados.get("retry-after") if encabezados else None
    try:
        return float(valor) if valor is not None else None
    except ValueError:
        return None


def es_reintentable(e: Exception) -> bool:
    status = getattr(e, "status", None)
    return status is None or status == 429 or status >= 500


def pedir(
    cliente: ClienteHTTP,
    url: str,
    params: Mapping[str, str] | None,
    encabezados: Mapping[str, str],
    *,
    limitador: LimitadorTasa | None = None,
    reintentos: int = 3,
    espera_base: float = 2.0,
    espera_max: float = 60.0,
    dormir: Dormir = time.sleep,
    tiempo_restante: TiempoRestante = None,
    timeout_s: float = TIMEOUT_S,
    cuerpo: bytes | None = None,
) -> Respuesta:
    """GET (o POST si viene `cuerpo`) con límite de tasa y reintentos. Regresa la respuesta 200 o lanza ErrorHTTP/SinTiempo."""
    intento = 0
    while True:
        if tiempo_restante is not None and tiempo_restante() < timeout_s + MARGEN_S:
            raise SinTiempo("sin tiempo para otra petición")
        if limitador is not None:
            limitador.esperar_turno()
        try:
            resp = cliente.get(url, params, encabezados) if cuerpo is None else cliente.post(url, cuerpo, encabezados)
            if resp.status != 200:
                raise ErrorHTTP(f"HTTP {resp.status}", resp.status, resp.cuerpo, _retry_after(resp.encabezados))
            return resp
        except ErrorHTTP as e:
            if intento >= reintentos or not es_reintentable(e):
                raise
            espera = min(espera_max, e.retry_after if e.retry_after is not None else espera_base * (2**intento))
            if tiempo_restante is not None and tiempo_restante() < espera + timeout_s + MARGEN_S:
                raise SinTiempo(f"sin tiempo para reintentar tras {e}") from e
            log.warning("falló %s (%s); reintento %d/%d en %.1f s", url, e, intento + 1, reintentos, espera)
            dormir(espera)
            intento += 1
