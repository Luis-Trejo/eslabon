"""Archivador diario PROVISIONAL de ingresos mensuales de empresas de Taiwán.

Las OpenAPI de TWSE y TPEx solo exponen la foto vigente del reporte mensual de ingresos
(t187ap05_*). Si no se guarda cada día, se pierde el "qué se sabía ese día". Este script baja
cada endpoint y guarda la respuesta CRUDA (gzip) sin tocarla, más una línea de manifiesto por
corrida y fuente.

Es provisional a propósito: nada de lakehouse ni esquema; después se migra a la arquitectura
que se decida. Solo usa biblioteca estándar.

Uso:
    python -I taiwan_ingresos.py                  # todas las fuentes
    python -I taiwan_ingresos.py --fuentes twse_t187ap05_L
    python -I taiwan_ingresos.py --dir C:\\otra\\ruta

Código de salida: 0 si todas las fuentes salieron bien, 1 si alguna falló.

Todo el contenido descargado se trata como dato: solo se cuenta, se hashea y se guarda.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import logging
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

USER_AGENT = "radar-mercados/0.1 (uso personal; archivo diario)"
TIMEOUT_S = 60
REINTENTOS = 3  # reintentos además del primer intento
ESPERA_BASE_S = 2.0  # espera exponencial: 2, 4, 8 s

# Fuentes oficiales (verificadas el 2026-10-21 en los swagger de cada bolsa).
FUENTES: dict[str, str] = {
    # 上市公司每月營業收入彙總表: empresas listadas en TWSE (TSMC 2330, UMC 2303...). ~1,090 filas.
    "twse_t187ap05_L": "https://openapi.twse.com.tw/v1/opendata/t187ap05_L",
    # 公開發行公司每月營業收入彙總表: públicas NO listadas (ni TWSE ni TPEx). ~300 filas.
    "twse_t187ap05_P": "https://openapi.twse.com.tw/v1/opendata/t187ap05_P",
    # 上櫃公司每月營業收入彙總表: empresas OTC de TPEx (群聯 8299, 穩懋 3105...). ~890 filas.
    "tpex_t187ap05_O": "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O",
    # 興櫃公司每月營業收入彙總表: mercado emergente de TPEx. ~370 filas.
    "tpex_t187ap05_R": "https://www.tpex.org.tw/openapi/v1/t187ap05_R",
}

DIR_DEFECTO = Path(__file__).resolve().parents[2] / "data" / "archivo" / "taiwan"

log = logging.getLogger("archivador_taiwan")

Lector = Callable[[str], bytes]


class ErrorHTTP(Exception):
    """Error de descarga con el estatus HTTP (None si no hubo respuesta)."""

    def __init__(self, mensaje: str, status: int | None = None):
        super().__init__(mensaje)
        self.status = status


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
    dormir: Callable[[float], None] = time.sleep,
) -> bytes:
    intento = 0
    while True:
        try:
            return leer(url)
        except Exception as e:  # el lector inyectado puede lanzar lo que sea
            if intento >= reintentos or not es_reintentable(e):
                raise
            espera = espera_base * (2**intento)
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


def ultimo_registro_ok(manifiesto: Path, fuente: str) -> dict | None:
    """Último registro exitoso (con sha256 y archivo) de la fuente en el manifiesto."""
    if not manifiesto.exists():
        return None
    ultimo = None
    with manifiesto.open(encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea:
                continue
            try:
                reg = json.loads(linea)
            except json.JSONDecodeError:
                continue
            if reg.get("fuente") == fuente and not reg.get("error") and reg.get("sha256"):
                ultimo = reg
    return ultimo


def guardar_sin_sobrescribir(destino: Path, contenido: bytes) -> Path:
    """Escribe a un temporal y lo renombra; si el nombre existe, agrega sufijo _1, _2..."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(destino.name + ".tmp")
    tmp.write_bytes(contenido)
    candidato, n = destino, 0
    while True:
        try:
            os.link(tmp, candidato)  # falla si ya existe: nunca sobrescribe
            break
        except FileExistsError:
            n += 1
            candidato = destino.with_name(destino.name.replace(".json.gz", f"_{n}.json.gz"))
    tmp.unlink()
    return candidato


def archivar_fuente(
    fuente: str,
    url: str,
    base: Path,
    leer: Lector,
    ahora: dt.datetime,
    dormir: Callable[[float], None] = time.sleep,
) -> dict:
    manifiesto = base / "manifiesto.jsonl"
    reg: dict = {
        "ingested_at": ahora.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "fuente": fuente,
        "url": url,
        "http_status": None,
        "bytes": None,
        "sha256": None,
        "filas": None,
        "periodos": None,
        "cambio_vs_anterior": None,
        "archivo": None,
        "error": None,
    }
    try:
        cuerpo = leer_con_reintentos(leer, url, dormir=dormir)
        reg["http_status"] = 200
        reg["bytes"] = len(cuerpo)
        reg["sha256"] = hashlib.sha256(cuerpo).hexdigest()
        reg["filas"], reg["periodos"] = contar_filas(cuerpo)
    except Exception as e:
        reg["http_status"] = reg["http_status"] or getattr(e, "status", None)
        reg["error"] = f"{type(e).__name__}: {e}"
        log.error("%s: %s", fuente, reg["error"])
        return reg

    anterior = ultimo_registro_ok(manifiesto, fuente)
    reg["cambio_vs_anterior"] = None if anterior is None else anterior["sha256"] != reg["sha256"]

    dia = ahora.strftime("%Y-%m-%d")
    dir_dia = base / fuente / f"fecha={dia}"
    # Idempotente: si ese día ya hay una copia con el mismo contenido, no se duplica.
    if anterior and anterior["sha256"] == reg["sha256"] and anterior.get("archivo"):
        previo = base / anterior["archivo"]
        if previo.parent == dir_dia and previo.exists():
            reg["archivo"] = anterior["archivo"]
            log.info("%s: sin cambio, ya archivado hoy en %s", fuente, reg["archivo"])
            return reg

    destino = dir_dia / f"{ahora.strftime('%H%M%S')}Z.json.gz"
    final = guardar_sin_sobrescribir(destino, gzip.compress(cuerpo, mtime=0))
    reg["archivo"] = final.relative_to(base).as_posix()
    log.info(
        "%s: %d filas, %d bytes, periodos %s, cambio=%s -> %s",
        fuente, reg["filas"], reg["bytes"], reg["periodos"], reg["cambio_vs_anterior"], reg["archivo"],
    )
    return reg


def escribir_manifiesto(base: Path, reg: dict) -> None:
    base.mkdir(parents=True, exist_ok=True)
    with (base / "manifiesto.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(reg, ensure_ascii=False) + "\n")


def configurar_log(base: Path) -> None:
    base.mkdir(parents=True, exist_ok=True)
    log.setLevel(logging.INFO)
    for h in list(log.handlers):
        log.removeHandler(h)
        h.close()
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", datefmt="%Y-%m-%dT%H:%M:%SZ")
    fmt.converter = time.gmtime  # el log va en UTC, igual que el manifiesto
    archivo = logging.FileHandler(base / "archivador.log", encoding="utf-8")
    archivo.setFormatter(fmt)
    log.addHandler(archivo)
    if sys.stderr is not None:  # con pythonw.exe (tarea programada) no hay consola
        consola = logging.StreamHandler(sys.stderr)
        consola.setFormatter(fmt)
        log.addHandler(consola)


def correr(
    base: Path,
    fuentes: dict[str, str],
    leer: Lector = leer_http,
    reloj: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.timezone.utc),
    dormir: Callable[[float], None] = time.sleep,
) -> int:
    """Archiva todas las fuentes. Regresa 0 si todo salió bien, 1 si alguna falló."""
    fallas = 0
    for fuente, url in fuentes.items():
        reg = archivar_fuente(fuente, url, base, leer, reloj(), dormir=dormir)
        escribir_manifiesto(base, reg)
        if reg["error"]:
            fallas += 1
    log.info("corrida terminada: %d fuentes, %d fallas", len(fuentes), fallas)
    return 1 if fallas else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dir", type=Path, default=DIR_DEFECTO, help="carpeta base del archivo")
    p.add_argument("--fuentes", nargs="*", choices=sorted(FUENTES), help="subconjunto de fuentes")
    args = p.parse_args(argv)
    configurar_log(args.dir)
    elegidas = {k: FUENTES[k] for k in (args.fuentes or FUENTES)}
    return correr(args.dir, elegidas)


if __name__ == "__main__":
    sys.exit(main())
