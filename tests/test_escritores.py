"""Pruebas de los escritores de bronze (carpeta local real y S3 con un cliente falso, sin AWS)."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # -I no agrega rutas

from eslabon.escritores import EscritorLocal, EscritorS3, llave_con_sufijo  # noqa: E402


class ErrorCliente(Exception):
    """Imita botocore.exceptions.ClientError (solo el atributo `response`)."""

    def __init__(self, codigo: str):
        super().__init__(codigo)
        self.response = {"Error": {"Code": codigo}}


class ParamValidationError(Exception):
    """Mismo nombre que la excepción de botocore cuando no conoce un parámetro."""


class S3Falso:
    def __init__(self, soporta_condicional: bool = True, pagina: int = 1000):
        self.objetos: dict[str, dict] = {}
        self.puts: list[dict] = []
        self.soporta_condicional = soporta_condicional
        self.pagina = pagina

    def put_object(self, **kw):
        self.puts.append(kw)
        if "IfNoneMatch" in kw:
            if not self.soporta_condicional:
                raise ParamValidationError("Unknown parameter in input: IfNoneMatch")
            if kw["Key"] in self.objetos:
                raise ErrorCliente("PreconditionFailed")
        self.objetos[kw["Key"]] = kw

    def get_object(self, Bucket, Key):
        if Key not in self.objetos:
            raise ErrorCliente("NoSuchKey")
        return {"Body": io.BytesIO(self.objetos[Key]["Body"])}

    def head_object(self, Bucket, Key):
        if Key not in self.objetos:
            raise ErrorCliente("404")
        return {}

    def list_objects_v2(self, Bucket, Prefix, ContinuationToken=None):
        ks = sorted(k for k in self.objetos if k.startswith(Prefix))
        ini = int(ContinuationToken or 0)
        trozo = ks[ini : ini + self.pagina]
        resp = {"Contents": [{"Key": k} for k in trozo], "IsTruncated": ini + self.pagina < len(ks)}
        if resp["IsTruncated"]:
            resp["NextContinuationToken"] = str(ini + self.pagina)
        return resp


class PruebasSufijo(unittest.TestCase):
    def test_sufijo_antes_de_la_primera_extension(self):
        self.assertEqual(llave_con_sufijo("a/b/140000Z.json.gz", 0), "a/b/140000Z.json.gz")
        self.assertEqual(llave_con_sufijo("a/b/140000Z.json.gz", 2), "a/b/140000Z_2.json.gz")
        self.assertEqual(llave_con_sufijo("a/140000Z.ok.json", 1), "a/140000Z_1.ok.json")
        # el orden lexicográfico respeta el orden de llegada
        self.assertLess("a/140000Z.ok.json", llave_con_sufijo("a/140000Z.ok.json", 1))


class PruebasEscritorS3(unittest.TestCase):
    def test_condicional_y_checksum_y_sufijo(self):
        s3 = S3Falso()
        esc = EscritorS3("b", cliente=s3)
        k1 = esc.escribir_nuevo("x/1.json.gz", b"a", tipo_contenido="application/gzip", metadata={"sha256": "f"})
        k2 = esc.escribir_nuevo("x/1.json.gz", b"b", tipo_contenido="application/gzip")
        self.assertEqual((k1, k2), ("x/1.json.gz", "x/1_1.json.gz"))
        self.assertTrue(all(p["ChecksumAlgorithm"] == "SHA256" and p["IfNoneMatch"] == "*" for p in s3.puts))
        self.assertEqual(s3.objetos[k1]["Metadata"], {"sha256": "f"})
        self.assertEqual(esc.leer(k1), b"a")

    def test_cae_a_head_si_boto3_no_soporta_condicional(self):
        s3 = S3Falso(soporta_condicional=False)
        esc = EscritorS3("b", cliente=s3)
        self.assertEqual(esc.escribir_nuevo("x/1.json", b"a", tipo_contenido="t"), "x/1.json")
        self.assertEqual(esc.escribir_nuevo("x/1.json", b"b", tipo_contenido="t"), "x/1_1.json")
        self.assertEqual(s3.objetos["x/1.json"]["Body"], b"a")

    def test_leer_inexistente_y_listar_paginado(self):
        s3 = S3Falso(pagina=2)
        esc = EscritorS3("b", cliente=s3)
        self.assertIsNone(esc.leer("nada"))
        self.assertFalse(esc.existe("nada"))
        for i in range(5):
            esc.escribir_nuevo(f"p/{i}.json", b"x", tipo_contenido="t")
        esc.escribir_nuevo("q/0.json", b"x", tipo_contenido="t")
        self.assertEqual(esc.listar("p/"), [f"p/{i}.json" for i in range(5)])

    def test_otros_errores_se_propagan(self):
        class S3Roto(S3Falso):
            def put_object(self, **kw):
                raise ErrorCliente("AccessDenied")

        with self.assertRaises(ErrorCliente):
            EscritorS3("b", cliente=S3Roto()).escribir_nuevo("x/1.json", b"a", tipo_contenido="t")


class PruebasEscritorLocal(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.esc = EscritorLocal(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_no_sobrescribe_y_lista(self):
        a = self.esc.escribir_nuevo("bronze/f/d/1.json.gz", b"a", tipo_contenido="t", metadata={"sha256": "x"})
        b = self.esc.escribir_nuevo("bronze/f/d/1.json.gz", b"b", tipo_contenido="t")
        self.assertEqual((a, b), ("bronze/f/d/1.json.gz", "bronze/f/d/1_1.json.gz"))
        self.assertEqual(self.esc.leer(a), b"a")
        self.assertEqual(self.esc.listar("bronze/f/"), [a, b])  # sin .meta ni .tmp
        self.assertIsNone(self.esc.leer("bronze/no"))

    def test_rechaza_llaves_que_escapan(self):
        for mala in ("../x", "/abs", "a\\b", "a/../b"):
            with self.assertRaises(ValueError):
                self.esc.escribir_nuevo(mala, b"", tipo_contenido="t")


if __name__ == "__main__":
    unittest.main()
