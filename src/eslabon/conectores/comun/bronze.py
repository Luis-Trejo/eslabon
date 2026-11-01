"""Observaciones en bronze: crudo intacto (gzip) + índice por contenido + un manifiesto por observación.

Mismo patrón que el conector de Taiwán, generalizado para respuestas paginadas de APIs:

    bronze/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z_<nnnn>.json.gz              crudo (bytes tal cual, gzip)
    bronze/_manifiestos/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z_<nnnn>.<ok|error>.json
    bronze/_contenido/<fuente>/<dataset>/<sha256[:2]>/<sha256>.json                    índice: sha256 -> archivo

- `fecha=` es la fecha UTC de **ingesta** (lo que sabíamos ese día), no la fecha de los datos.
- `<nnnn>` es el número de petición dentro de la corrida: el orden lexicográfico es el orden de llegada.
- Idempotencia: si el mismo contenido (sha256 de los bytes crudos) ya está guardado, no se vuelve a escribir;
  el manifiesto de la observación apunta al archivo existente con `reutilizado: true`. Así reintentar una tanda no
  duplica crudos, pero sí queda la evidencia de que ese día se volvió a observar lo mismo.
- Cada objeto se escribe una sola vez (`escribir_nuevo`, PUT condicional con checksum SHA-256: Object Lock).
- La solicitud se guarda en el manifiesto **sin credenciales** (solo URL y parámetros).
"""

from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import logging

from eslabon.escritores import Escritor

PREFIJO = "bronze"
log = logging.getLogger("eslabon.bronze")


def iso(ahora: dt.datetime) -> str:
    return ahora.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def prefijo_datos(fuente: str, dataset: str) -> str:
    return f"{PREFIJO}/{fuente}/{dataset}/"


def prefijo_manifiestos(fuente: str, dataset: str) -> str:
    return f"{PREFIJO}/_manifiestos/{fuente}/{dataset}/"


def _sello(ahora: dt.datetime, secuencia: int) -> str:
    return f"{ahora.astimezone(dt.timezone.utc):%H%M%S}Z_{secuencia:04d}"


def llave_dato(fuente: str, dataset: str, ahora: dt.datetime, secuencia: int, extension: str = "json") -> str:
    return (f"{prefijo_datos(fuente, dataset)}fecha={ahora.astimezone(dt.timezone.utc):%Y-%m-%d}/"
            f"{_sello(ahora, secuencia)}.{extension}.gz")


def llave_manifiesto(fuente: str, dataset: str, ahora: dt.datetime, secuencia: int, ok: bool) -> str:
    estado = "ok" if ok else "error"
    return (
        f"{prefijo_manifiestos(fuente, dataset)}fecha={ahora.astimezone(dt.timezone.utc):%Y-%m-%d}/"
        f"{_sello(ahora, secuencia)}.{estado}.json"
    )


def llave_contenido(fuente: str, dataset: str, sha256: str) -> str:
    return f"{PREFIJO}/_contenido/{fuente}/{dataset}/{sha256[:2]}/{sha256}.json"


def huella(solicitud: dict) -> str:
    """Hash estable de la solicitud (URL + parámetros, sin credenciales)."""
    return hashlib.sha256(json.dumps(solicitud, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def guardar_observacion(
    escritor: Escritor,
    *,
    conector: str,
    version: str,
    fuente: str,
    dataset: str,
    ahora: dt.datetime,
    secuencia: int,
    solicitud: dict,
    cuerpo: bytes | None,
    http_status: int | None,
    extra: dict | None = None,
    error: str | None = None,
    extension: str = "json",
) -> dict:
    """Guarda el crudo (si hay y es nuevo) y el manifiesto. Regresa el registro del manifiesto.

    Si `error` viene, solo se escribe el manifiesto `.error.json` (con el cuerpo de error recortado en `extra`).
    """
    reg: dict = {
        "ingested_at": iso(ahora),
        "conector": conector,
        "version_conector": version,
        "fuente": fuente,
        "dataset": dataset,
        "solicitud": solicitud,
        "huella_solicitud": huella(solicitud),
        "http_status": http_status,
        "bytes": None,
        "bytes_gzip": None,
        "sha256": None,
        "archivo": None,
        "reutilizado": False,
        "error": error,
        **(extra or {}),
    }
    if error is None and cuerpo is not None:
        try:
            sha = hashlib.sha256(cuerpo).hexdigest()
            reg["sha256"], reg["bytes"] = sha, len(cuerpo)
            indice = llave_contenido(fuente, dataset, sha)
            previo = escritor.leer(indice)
            if previo is not None:
                reg["archivo"] = json.loads(previo.decode("utf-8"))["archivo"]
                reg["reutilizado"] = True
            else:
                comprimido = gzip.compress(cuerpo, mtime=0)
                reg["bytes_gzip"] = len(comprimido)
                reg["archivo"] = escritor.escribir_nuevo(
                    llave_dato(fuente, dataset, ahora, secuencia, extension),
                    comprimido,
                    tipo_contenido="application/gzip",
                    metadata={
                        "sha256": sha,  # de los bytes crudos (sin gzip)
                        "bytes-crudos": str(len(cuerpo)),
                        "ingested-at": reg["ingested_at"],
                        "conector": f"{conector}/{version}",
                        "huella-solicitud": reg["huella_solicitud"],
                    },
                )
                indice_cuerpo = json.dumps({"sha256": sha, "archivo": reg["archivo"], "ingested_at": reg["ingested_at"]})
                try:
                    escritor.escribir_nuevo(indice, indice_cuerpo.encode("utf-8"), tipo_contenido="application/json")
                except Exception as e:  # el crudo ya quedó; sin índice solo se pierde la deduplicación
                    log.warning("no se pudo escribir el índice %s: %s", indice, type(e).__name__)
        except Exception as e:
            reg["error"] = f"guardar: {type(e).__name__}: {e}"
    contenido = (json.dumps(reg, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    reg["manifiesto"] = escritor.escribir_nuevo(
        llave_manifiesto(fuente, dataset, ahora, secuencia, ok=not reg["error"]),
        contenido,
        tipo_contenido="application/json",
    )
    return reg


def leer_crudo(escritor: Escritor, manifiesto: dict, verificar: bool = True) -> bytes:
    """Bytes crudos de una observación (des-gzip). Con `verificar`, exige que el sha256 coincida (crudo intacto)."""
    archivo = manifiesto.get("archivo")
    if not archivo:
        raise ValueError("el manifiesto no tiene archivo")
    comprimido = escritor.leer(archivo)
    if comprimido is None:
        raise FileNotFoundError(archivo)
    crudo = gzip.decompress(comprimido)
    if verificar and hashlib.sha256(crudo).hexdigest() != manifiesto.get("sha256"):
        raise ValueError(f"sha256 no coincide en {archivo}: el crudo fue alterado o el manifiesto no corresponde")
    return crudo


def listar_manifiestos_ok(escritor: Escritor, fuente: str, dataset: str, desde_fecha: str | None = None) -> list[str]:
    """Llaves de manifiestos `.ok.json` de un dataset (opcionalmente con fecha de ingesta >= `desde_fecha`)."""
    prefijo = prefijo_manifiestos(fuente, dataset)
    llaves = [k for k in escritor.listar(prefijo) if k.endswith(".ok.json")]
    if desde_fecha:
        llaves = [k for k in llaves if k[len(prefijo) :].split("/", 1)[0] >= f"fecha={desde_fecha}"]
    return llaves


def leer_manifiesto(escritor: Escritor, llave: str) -> dict:
    crudo = escritor.leer(llave)
    if crudo is None:
        raise FileNotFoundError(llave)
    return json.loads(crudo.decode("utf-8"))
