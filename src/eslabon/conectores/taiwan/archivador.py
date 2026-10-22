"""Archivador de ingresos mensuales de Taiwán hacia bronze (versión nube de
`scripts/archivar/taiwan_ingresos.py`).

Misma lógica que el archivador provisional (mismas 4 fuentes, reintentos, validación, sha256 de
los bytes crudos, idempotencia por día y detección de cambio), pero el almacén es un **escritor
inyectado** (`eslabon.escritores`): carpeta local en pruebas, S3 en Lambda.

Llaves en bronze:

    bronze/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z.json.gz            crudo, gzip, hora UTC
    bronze/_manifiestos/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z.<ok|error>.json

Un manifiesto por observación (no un JSONL que se va agrandando): cada objeto se escribe una sola
vez, nunca hay dos escrituras al mismo objeto y el estado (ok/error) va en la llave para poder
encontrar el último registro exitoso con un LIST, sin leer todos.

Todo el contenido descargado se trata como dato: solo se valida que sea una lista JSON, se cuenta,
se hashea y se guarda. Nunca se interpreta como instrucción.
"""

from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import logging
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable

from eslabon.escritores import Escritor

VERSION = "0.1.0"
USER_AGENT = f"eslabon/{VERSION} (uso personal; archivo diario de datos abiertos)"
TIMEOUT_S = 20  # menor que el provisional (60): la Lambda tiene 2 min en total
REINTENTOS = 2  # además del primer intento
ESPERA_BASE_S = 2.0  # 2, 4 s
MARGEN_S = 5.0  # tiempo que se reserva para escribir el manifiesto
MESES_BUSQUEDA = 36  # hasta cuántos meses atrás se busca el último manifiesto exitoso
PREFIJO = "bronze"

log = logging.getLogger("eslabon.taiwan")

Lector = Callable[[str], bytes]
Reloj = Callable[[], dt.datetime]
Dormir = Callable[[float], None]
TiempoRestante = Callable[[], float] | None


@dataclass(frozen=True)
class Fuente:
    id: str  # mismo identificador que el archivador provisional (carpeta local)
    fuente: str  # twse | tpex
    dataset: str
    url: str


# Fuentes oficiales (verificadas el 2026-10-21 en los swagger de cada bolsa).
FUENTES: dict[str, Fuente] = {
    f.id: f
    for f in (
        # 上市公司每月營業收入彙總表: listadas en TWSE (TSMC 2330, UMC 2303...). ~1,090 filas.
        Fuente("twse_t187ap05_L", "twse", "t187ap05_L", "https://openapi.twse.com.tw/v1/opendata/t187ap05_L"),
        # 公開發行公司每月營業收入彙總表: públicas NO listadas. ~300 filas.
        Fuente("twse_t187ap05_P", "twse", "t187ap05_P", "https://openapi.twse.com.tw/v1/opendata/t187ap05_P"),
        # 上櫃公司每月營業收入彙總表: OTC de TPEx (群聯 8299, 穩懋 3105...). ~890 filas.
        Fuente("tpex_t187ap05_O", "tpex", "t187ap05_O", "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O"),
        # 興櫃公司每月營業收入彙總表: mercado emergente de TPEx. ~370 filas.
        Fuente("tpex_t187ap05_R", "tpex", "t187ap05_R", "https://www.tpex.org.tw/openapi/v1/t187ap05_R"),
    )
}


class ErrorHTTP(Exception):
    """Error de descarga con el estatus HTTP (None si no hubo respuesta)."""

    def __init__(self, mensaje: str, status: int | None = None):
        super().__init__(mensaje)
        self.status = status


class SinTiempo(Exception):
    """No queda tiempo de Lambda suficiente para intentar (o reintentar) una descarga."""


# ---------------------------------------------------------------- descarga (igual que el provisional)


def leer_http(url: str) -> bytes:
    """Lector real: GET con User-Agent propio y timeout. Lanza ErrorHTTP si no es 200."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            status = resp.status
            cuerpo = resp.read()
    except urllib.error.HTTPError as e:
        raise ErrorHTTP(f"HTTP {e.code}: {e.reason}", e.code) from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ErrorHTTP(f"sin respuesta: {e}", None) from e
    if status != 200:
        raise ErrorHTTP(f"HTTP {status}", status)
    return cuerpo


def es_reintentable(e: Exception) -> bool:
    status = getattr(e, "status", None)
    # Sin respuesta, 429 o 5xx: vale la pena reintentar. Otros 4xx no.
    return status is None or status == 429 or status >= 500


def leer_con_reintentos(
    leer: Lector,
    url: str,
    reintentos: int = REINTENTOS,
    espera_base: float = ESPERA_BASE_S,
    dormir: Dormir = time.sleep,
    tiempo_restante: TiempoRestante = None,
) -> bytes:
    intento = 0
    while True:
        try:
            return leer(url)
        except Exception as e:  # el lector inyectado puede lanzar lo que sea
            if intento >= reintentos or not es_reintentable(e):
                raise
            espera = espera_base * (2**intento)
            if tiempo_restante is not None and tiempo_restante() < espera + TIMEOUT_S + MARGEN_S:
                raise SinTiempo(f"sin tiempo para reintentar tras: {e}") from e
            log.warning("falló %s (%s); reintento %d/%d en %.0f s", url, e, intento + 1, reintentos, espera)
            dormir(espera)
            intento += 1


def contar_filas(cuerpo: bytes) -> tuple[int, list[str]]:
    """Valida que sea una lista JSON no vacía. Regresa (filas, periodos 資料年月 distintos)."""
    datos = json.loads(cuerpo.decode("utf-8-sig"))
    if not isinstance(datos, list):
        raise ValueError(f"se esperaba una lista JSON y llegó {type(datos).__name__}")
    if not datos:
        raise ValueError("lista JSON vacía")
    periodos = sorted({str(r.get("資料年月")) for r in datos if isinstance(r, dict) and "資料年月" in r})
    return len(datos), periodos


# ---------------------------------------------------------------- llaves y manifiestos


def _hhmmss(ahora: dt.datetime) -> str:
    return ahora.strftime("%H%M%S") + "Z"


def prefijo_datos(f: Fuente) -> str:
    return f"{PREFIJO}/{f.fuente}/{f.dataset}/"


def prefijo_manifiestos(f: Fuente) -> str:
    return f"{PREFIJO}/_manifiestos/{f.fuente}/{f.dataset}/"


def llave_dato(f: Fuente, ahora: dt.datetime) -> str:
    return f"{prefijo_datos(f)}fecha={ahora:%Y-%m-%d}/{_hhmmss(ahora)}.json.gz"


def llave_manifiesto(f: Fuente, ahora: dt.datetime, ok: bool) -> str:
    return f"{prefijo_manifiestos(f)}fecha={ahora:%Y-%m-%d}/{_hhmmss(ahora)}.{'ok' if ok else 'error'}.json"


def _meses_atras(ahora: dt.datetime, n: int):
    anio, mes = ahora.year, ahora.month
    for _ in range(n):
        yield f"{anio:04d}-{mes:02d}"
        anio, mes = (anio, mes - 1) if mes > 1 else (anio - 1, 12)


def ultimo_manifiesto_ok(escritor: Escritor, f: Fuente, ahora: dt.datetime) -> dict | None:
    """Último manifiesto exitoso de la fuente: busca mes por mes hacia atrás (un LIST por mes)."""
    for mes in _meses_atras(ahora, MESES_BUSQUEDA):
        oks = [k for k in escritor.listar(f"{prefijo_manifiestos(f)}fecha={mes}") if k.endswith(".ok.json")]
        if oks:
            crudo = escritor.leer(max(oks))
            if crudo is None:
                return None
            reg = json.loads(crudo.decode("utf-8"))
            return reg if reg.get("sha256") and not reg.get("error") else None
    return None


def _iso(ahora: dt.datetime) -> str:
    return ahora.isoformat(timespec="seconds").replace("+00:00", "Z")


# ---------------------------------------------------------------- archivo


def archivar_fuente(
    f: Fuente,
    escritor: Escritor,
    leer: Lector,
    ahora: dt.datetime,
    dormir: Dormir = time.sleep,
    tiempo_restante: TiempoRestante = None,
) -> dict:
    """Baja una fuente y guarda el crudo si hace falta. Regresa el registro del manifiesto."""
    reg: dict = {
        "ingested_at": _iso(ahora),
        "conector": "taiwan",
        "version_conector": VERSION,
        "id_fuente": f.id,
        "fuente": f.fuente,
        "dataset": f.dataset,
        "url": f.url,
        "http_status": None,
        "bytes": None,
        "bytes_gzip": None,
        "sha256": None,
        "filas": None,
        "periodos": None,
        "cambio_vs_anterior": None,
        "archivo": None,
        "reutilizado": False,
        "error": None,
    }
    try:
        if tiempo_restante is not None and tiempo_restante() < TIMEOUT_S + MARGEN_S:
            raise SinTiempo("sin tiempo para descargar")
        cuerpo = leer_con_reintentos(leer, f.url, dormir=dormir, tiempo_restante=tiempo_restante)
        reg["http_status"] = 200
        reg["bytes"] = len(cuerpo)
        reg["sha256"] = hashlib.sha256(cuerpo).hexdigest()
        reg["filas"], reg["periodos"] = contar_filas(cuerpo)

        anterior = ultimo_manifiesto_ok(escritor, f, ahora)
        reg["cambio_vs_anterior"] = None if anterior is None else anterior["sha256"] != reg["sha256"]

        # Idempotente: si ese día ya hay una copia con el mismo contenido, no se duplica.
        particion = f"{prefijo_datos(f)}fecha={ahora:%Y-%m-%d}/"
        previo = (anterior or {}).get("archivo")
        if (
            anterior
            and anterior["sha256"] == reg["sha256"]
            and previo
            and previo.startswith(particion)
            and escritor.existe(previo)
        ):
            reg["archivo"] = previo
            reg["reutilizado"] = True
            log.info("%s: sin cambio, ya archivado hoy en %s", f.id, previo)
            return reg

        comprimido = gzip.compress(cuerpo, mtime=0)
        reg["bytes_gzip"] = len(comprimido)
        reg["archivo"] = escritor.escribir_nuevo(
            llave_dato(f, ahora),
            comprimido,
            tipo_contenido="application/gzip",
            metadata={
                "sha256": reg["sha256"],  # de los bytes crudos (sin gzip)
                "bytes-crudos": str(reg["bytes"]),
                "filas": str(reg["filas"]),
                "ingested-at": reg["ingested_at"],
                "fuente-url": f.url,
                "conector": f"taiwan/{VERSION}",
            },
        )
        log.info(
            "%s: %d filas, %d bytes, periodos %s, cambio=%s -> %s",
            f.id, reg["filas"], reg["bytes"], reg["periodos"], reg["cambio_vs_anterior"], reg["archivo"],
        )
    except Exception as e:
        reg["http_status"] = reg["http_status"] or getattr(e, "status", None)
        reg["error"] = f"{type(e).__name__}: {e}"
        log.error("%s: %s", f.id, reg["error"])
    return reg


def escribir_manifiesto(escritor: Escritor, f: Fuente, reg: dict, ahora: dt.datetime) -> str:
    contenido = (json.dumps(reg, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    return escritor.escribir_nuevo(
        llave_manifiesto(f, ahora, ok=not reg["error"]), contenido, tipo_contenido="application/json"
    )


def correr(
    escritor: Escritor,
    fuentes: dict[str, Fuente],
    leer: Lector | None = None,
    reloj: Reloj | None = None,
    dormir: Dormir = time.sleep,
    tiempo_restante: TiempoRestante = None,
) -> dict:
    """Archiva todas las fuentes. Regresa un resumen; `fallas` > 0 si alguna salió mal."""
    leer = leer or leer_http
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    registros = []
    fallas = 0
    for f in fuentes.values():
        ahora = reloj()
        reg = archivar_fuente(f, escritor, leer, ahora, dormir=dormir, tiempo_restante=tiempo_restante)
        try:
            reg["manifiesto"] = escribir_manifiesto(escritor, f, reg, ahora)
        except Exception as e:  # sin manifiesto no hay evidencia: cuenta como falla
            reg["manifiesto"] = None
            reg["error"] = reg["error"] or f"manifiesto: {type(e).__name__}: {e}"
            log.error("%s: no se pudo escribir el manifiesto: %s", f.id, e)
        if reg["error"]:
            fallas += 1
        registros.append(reg)
    log.info("corrida terminada: %d fuentes, %d fallas", len(fuentes), fallas)
    return {"fuentes": len(fuentes), "fallas": fallas, "registros": registros}
