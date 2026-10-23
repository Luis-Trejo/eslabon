"""Almacén de silver: a diferencia de bronze, silver SÍ se reescribe (es derivado y se regenera desde bronze).

Vive en otro bucket (`eslabon-silver-<cuenta>`, versionado y sin Object Lock) para no chocar con la retención de
bronze. Llaves:

    silver/barras_diarias/fuente=<f>/anio=<AAAA>/datos.parquet
    silver/acciones_corporativas/fuente=<f>/anio=<AAAA>/datos.parquet
    silver/_estado/transformacion.json
    silver/_calidad/fecha=AAAA-MM-DD/<HHMMSS>Z.json
"""

from __future__ import annotations

from pathlib import Path


class AlmacenLocal:
    def __init__(self, raiz: Path):
        self.raiz = Path(raiz)

    def _ruta(self, llave: str) -> Path:
        if not llave or llave.startswith("/") or ".." in llave.split("/"):
            raise ValueError(f"llave inválida: {llave!r}")
        return self.raiz.joinpath(*llave.split("/"))

    def leer(self, llave: str) -> bytes | None:
        r = self._ruta(llave)
        return r.read_bytes() if r.is_file() else None

    def escribir(self, llave: str, contenido: bytes, tipo_contenido: str = "application/octet-stream") -> str:
        r = self._ruta(llave)
        r.parent.mkdir(parents=True, exist_ok=True)
        tmp = r.with_name(r.name + ".tmp")
        tmp.write_bytes(contenido)
        tmp.replace(r)
        return llave

    def listar(self, prefijo: str) -> list[str]:
        if not self.raiz.exists():
            return []
        return sorted(p.relative_to(self.raiz).as_posix() for p in self.raiz.rglob("*")
                      if p.is_file() and not p.name.endswith(".tmp")
                      and p.relative_to(self.raiz).as_posix().startswith(prefijo))


class AlmacenS3:
    def __init__(self, bucket: str, cliente=None):
        self.bucket = bucket
        if cliente is None:
            import boto3

            cliente = boto3.client("s3")
        self.s3 = cliente

    def leer(self, llave):
        try:
            return self.s3.get_object(Bucket=self.bucket, Key=llave)["Body"].read()
        except Exception as e:
            codigo = getattr(e, "response", {}).get("Error", {}).get("Code") if hasattr(e, "response") else None
            if codigo in ("NoSuchKey", "404"):
                return None
            raise

    def escribir(self, llave, contenido, tipo_contenido="application/octet-stream"):
        self.s3.put_object(Bucket=self.bucket, Key=llave, Body=contenido, ContentType=tipo_contenido,
                           ChecksumAlgorithm="SHA256")
        return llave

    def listar(self, prefijo):
        llaves, args = [], {"Bucket": self.bucket, "Prefix": prefijo}
        while True:
            resp = self.s3.list_objects_v2(**args)
            llaves.extend(o["Key"] for o in resp.get("Contents", []))
            if not resp.get("IsTruncated"):
                return sorted(llaves)
            args["ContinuationToken"] = resp["NextContinuationToken"]
