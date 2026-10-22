"""Escritores de bronze: dónde quedan los objetos crudos.

Un "escritor" abstrae el almacén para que la misma lógica de un conector corra igual en la PC
(carpeta local, para pruebas) y en Lambda (S3). Todos cumplen la misma regla de bronze:
**nunca sobrescriben**. Si la llave ya existe, se guarda con sufijo `_1`, `_2`... antes de la
primera extensión (`140000Z.json.gz` -> `140000Z_1.json.gz`), así el orden lexicográfico sigue
siendo el orden de llegada.

Solo biblioteca estándar; boto3 se importa de forma perezosa (viene incluido en el runtime de
Lambda y no hace falta para las pruebas).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

MAX_SUFIJOS = 100


class Escritor(Protocol):
    def escribir_nuevo(
        self, llave: str, contenido: bytes, *, tipo_contenido: str, metadata: dict[str, str] | None = None
    ) -> str:
        """Escribe sin sobrescribir. Regresa la llave final (con sufijo si hizo falta)."""

    def leer(self, llave: str) -> bytes | None:
        """Contenido del objeto o None si no existe."""

    def existe(self, llave: str) -> bool: ...

    def listar(self, prefijo: str) -> list[str]:
        """Llaves que empiezan con `prefijo`, en orden lexicográfico ascendente."""


def llave_con_sufijo(llave: str, n: int) -> str:
    """`a/b/140000Z.json.gz`, 1 -> `a/b/140000Z_1.json.gz`."""
    if n == 0:
        return llave
    carpeta, _, nombre = llave.rpartition("/")
    base, punto, ext = nombre.partition(".")
    nuevo = f"{base}_{n}{punto}{ext}"
    return f"{carpeta}/{nuevo}" if carpeta else nuevo


def _validar_llave(llave: str) -> None:
    if not llave or llave.startswith("/") or "\\" in llave or ".." in llave.split("/"):
        raise ValueError(f"llave inválida: {llave!r}")


class EscritorLocal:
    """Guarda en una carpeta local (pruebas y corridas en la PC). La metadata va en `<archivo>.meta`."""

    def __init__(self, raiz: Path):
        self.raiz = Path(raiz)

    def _ruta(self, llave: str) -> Path:
        _validar_llave(llave)
        return self.raiz.joinpath(*llave.split("/"))

    def escribir_nuevo(self, llave, contenido, *, tipo_contenido, metadata=None):
        destino = self._ruta(llave)
        destino.parent.mkdir(parents=True, exist_ok=True)
        tmp = destino.with_name(destino.name + ".tmp")
        tmp.write_bytes(contenido)
        try:
            for n in range(MAX_SUFIJOS):
                candidata = llave_con_sufijo(llave, n)
                try:
                    os.link(tmp, self._ruta(candidata))  # falla si ya existe: nunca sobrescribe
                except FileExistsError:
                    continue
                if metadata:
                    meta = "\n".join(f"{k}={v}" for k, v in sorted(metadata.items()))
                    self._ruta(candidata).with_name(self._ruta(candidata).name + ".meta").write_text(
                        f"content-type={tipo_contenido}\n{meta}\n", encoding="utf-8"
                    )
                return candidata
            raise FileExistsError(f"demasiadas copias de {llave}")
        finally:
            tmp.unlink(missing_ok=True)

    def leer(self, llave):
        ruta = self._ruta(llave)
        return ruta.read_bytes() if ruta.is_file() else None

    def existe(self, llave):
        return self._ruta(llave).is_file()

    def listar(self, prefijo):
        if not self.raiz.exists():
            return []
        llaves = []
        for p in self.raiz.rglob("*"):
            if p.is_file() and not p.name.endswith((".tmp", ".meta")):
                llave = p.relative_to(self.raiz).as_posix()
                if llave.startswith(prefijo):
                    llaves.append(llave)
        return sorted(llaves)


def _codigo_error(e: Exception) -> str | None:
    """Código de un botocore ClientError sin importar botocore."""
    respuesta = getattr(e, "response", None)
    if isinstance(respuesta, dict):
        return respuesta.get("Error", {}).get("Code")
    return None


class EscritorS3:
    """Guarda en un bucket S3 (bronze con versionado y Object Lock).

    - Escritura condicional `If-None-Match: *`: S3 rechaza con 412 si la llave ya existe, así que
      dos escritores nunca pisan el mismo objeto. Si el boto3 del runtime es viejo y no conoce el
      parámetro, cae a HEAD + PUT (seguro porque la Lambda tiene concurrencia reservada 1).
    - Siempre manda checksum SHA-256: los buckets con Object Lock exigen checksum en cada PUT.
    """

    def __init__(self, bucket: str, cliente=None):
        self.bucket = bucket
        if cliente is None:
            import boto3  # perezoso: viene en el runtime de Lambda

            cliente = boto3.client("s3")
        self.s3 = cliente
        self._sin_condicional = False

    def _put(self, llave, contenido, tipo_contenido, metadata, condicional):
        args = {
            "Bucket": self.bucket,
            "Key": llave,
            "Body": contenido,
            "ContentType": tipo_contenido,
            "Metadata": metadata or {},
            "ChecksumAlgorithm": "SHA256",
        }
        if condicional:
            args["IfNoneMatch"] = "*"
        self.s3.put_object(**args)

    def escribir_nuevo(self, llave, contenido, *, tipo_contenido, metadata=None):
        _validar_llave(llave)
        for n in range(MAX_SUFIJOS):
            candidata = llave_con_sufijo(llave, n)
            if self._sin_condicional:
                if self.existe(candidata):
                    continue
                self._put(candidata, contenido, tipo_contenido, metadata, condicional=False)
                return candidata
            try:
                self._put(candidata, contenido, tipo_contenido, metadata, condicional=True)
                return candidata
            except Exception as e:
                if _codigo_error(e) in ("PreconditionFailed", "ConditionalRequestConflict"):
                    continue  # ya existe (o alguien la escribe ahora): probar el siguiente sufijo
                if type(e).__name__ == "ParamValidationError":
                    self._sin_condicional = True  # boto3 sin soporte de IfNoneMatch
                    if self.existe(candidata):
                        continue
                    self._put(candidata, contenido, tipo_contenido, metadata, condicional=False)
                    return candidata
                raise
        raise FileExistsError(f"demasiadas copias de {llave}")

    def leer(self, llave):
        try:
            resp = self.s3.get_object(Bucket=self.bucket, Key=llave)
        except Exception as e:
            if _codigo_error(e) in ("NoSuchKey", "404"):
                return None
            raise
        return resp["Body"].read()

    def existe(self, llave):
        try:
            self.s3.head_object(Bucket=self.bucket, Key=llave)
            return True
        except Exception as e:
            if _codigo_error(e) in ("404", "NoSuchKey", "NotFound"):
                return False
            raise

    def listar(self, prefijo):
        llaves: list[str] = []
        args = {"Bucket": self.bucket, "Prefix": prefijo}
        while True:
            resp = self.s3.list_objects_v2(**args)
            llaves.extend(o["Key"] for o in resp.get("Contents", []))
            if not resp.get("IsTruncated"):
                break
            args["ContinuationToken"] = resp["NextContinuationToken"]
        return sorted(llaves)
