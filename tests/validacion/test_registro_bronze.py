"""Registro de intentos en bronze (H-2): un objeto por corrida, nunca se reescribe, N reconstruible del prefijo."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from eslabon.escritores import EscritorLocal, EscritorS3
from eslabon.validacion import RegistroIntentos
from eslabon.validacion.registro import VARIABLE_DESTINO, commit_git, reconstruir_conteo_por_familia


def test_un_objeto_por_corrida_con_campos_completos(tmp_path):
    esc = EscritorLocal(tmp_path / "bucket")
    reg = RegistroIntentos(escritor=esc)
    f = datetime(2026, 10, 22, 23, 5, tzinfo=timezone.utc)
    fila = reg.registrar("C1-trend", {"ventana": 200}, {"sharpe": 0.05}, hipotesis="C1", fecha=f,
                         datos={"tabla": "silver/barras_diarias", "inicio": "2016-01-01", "fin": "2026-10-21",
                                "snapshot": "abc"}, commit="deadbeef", semilla=42)
    assert fila["llave"].startswith("registry/intentos/familia=C1-trend/fecha=2026-10-22/230500Z_")
    guardado = json.loads(esc.leer(fila["llave"]))
    for campo in ("hash", "familia", "datos", "commit", "semilla", "metricas", "configuracion", "fecha"):
        assert campo in guardado
    assert guardado["semilla"] == 42 and guardado["commit"] == "deadbeef" and guardado["datos"]["snapshot"] == "abc"


def test_append_only_misma_config_y_mismo_segundo_no_pisa(tmp_path):
    esc = EscritorLocal(tmp_path / "bucket")
    reg = RegistroIntentos(escritor=esc)
    f = datetime(2026, 10, 22, 23, 5, tzinfo=timezone.utc)
    a = reg.registrar("F", {"x": 1}, {"sharpe": 0.1}, fecha=f, commit="c")
    b = reg.registrar("F", {"x": 1}, {"sharpe": 0.2}, fecha=f, commit="c")  # re-corrida en el mismo segundo
    assert a["llave"] != b["llave"] and b["llave"].endswith("_1.json")
    assert json.loads(esc.leer(a["llave"]))["metricas"]["sharpe"] == 0.1  # el primero sigue intacto
    reg.registrar("G/raro", {"y": 2}, {"sharpe": -0.1}, commit="c")
    assert reg.contar() == 2 and reg.contar(unicos=False) == 3
    assert reconstruir_conteo_por_familia(esc) == {"F": 1, "G/raro": 1}
    assert reconstruir_conteo_por_familia(esc, unicos=False) == {"F": 2, "G/raro": 1}
    assert all("familia=G_raro" in k or "familia=F" in k for k in esc.listar("registry/"))
    assert list(reg.sharpes("F")) == [0.2]  # último valor por configuración


class S3Falso:
    """Cliente S3 mínimo con la semántica de PUT condicional y checksum exigido (Object Lock)."""

    def __init__(self):
        self.objetos, self.puts = {}, []

    def put_object(self, **kw):
        assert kw["ChecksumAlgorithm"] == "SHA256"
        self.puts.append(kw)
        if kw.get("IfNoneMatch") == "*" and kw["Key"] in self.objetos:
            e = Exception("PreconditionFailed")
            e.response = {"Error": {"Code": "PreconditionFailed"}}
            raise e
        self.objetos[kw["Key"]] = kw["Body"]

    def get_object(self, Bucket, Key):
        import io

        return {"Body": io.BytesIO(self.objetos[Key])}

    def list_objects_v2(self, **kw):
        return {"Contents": [{"Key": k} for k in sorted(self.objetos) if k.startswith(kw["Prefix"])],
                "IsTruncated": False}


def test_destino_s3_escritura_condicional_con_checksum():
    s3 = S3Falso()
    reg = RegistroIntentos.desde_destino("s3://eslabon-bronze-881953411486/registry/intentos/", cliente_s3=s3)
    assert isinstance(reg.escritor, EscritorS3) and reg.prefijo == "registry/intentos/"
    f = datetime(2026, 10, 22, 23, 5, tzinfo=timezone.utc)
    reg.registrar("F", {"x": 1}, {"sharpe": 0.1}, fecha=f, commit="c")
    reg.registrar("F", {"x": 1}, {"sharpe": 0.1}, fecha=f, commit="c")
    assert all(p["IfNoneMatch"] == "*" for p in s3.puts)
    assert len(s3.objetos) == 2  # el segundo cayó en sufijo _1, no sobrescribió
    assert reconstruir_conteo_por_familia(reg.escritor) == {"F": 1}


def test_desde_entorno_y_validaciones(tmp_path):
    reg = RegistroIntentos.desde_entorno({VARIABLE_DESTINO: str(tmp_path / "i.jsonl")})
    assert reg.ruta == tmp_path / "i.jsonl"
    with pytest.raises(ValueError):
        RegistroIntentos.desde_entorno({})
    with pytest.raises(ValueError):
        RegistroIntentos()
    with pytest.raises(ValueError):
        RegistroIntentos.desde_destino("s3://solo-bucket")


def test_commit_git_no_truena():
    c = commit_git()
    assert c is None or len(c.split("-")[0]) == 40
