"""Pruebas del handler de Lambda del archivador de Taiwán con escritor y lector falsos (sin red ni AWS).

Correr con:
    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I -m unittest discover -s C:\\Dev\\radar-mercados\\tests
"""

from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import logging
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # -I no agrega rutas

from eslabon.conectores.taiwan import archivador as ar  # noqa: E402
from eslabon.conectores.taiwan import handler as hd  # noqa: E402
from eslabon.escritores import llave_con_sufijo  # noqa: E402

L = ar.FUENTES["twse_t187ap05_L"]
O = ar.FUENTES["tpex_t187ap05_O"]


def cuerpo(*filas: tuple[str, str, str]) -> bytes:
    datos = [{"資料年月": per, "公司代號": cod, "營業收入-當月營收": rev} for per, cod, rev in filas]
    return json.dumps(datos, ensure_ascii=False).encode("utf-8")


V1 = cuerpo(("11509", "2330", "511857399"), ("11509", "2303", "25350431"))
V2 = cuerpo(("11509", "2330", "511857399"), ("11509", "2303", "25350432"))  # corrección


class EscritorFalso:
    """Almacén en memoria con la misma regla que bronze: nunca sobrescribe."""

    def __init__(self):
        self.objetos: dict[str, bytes] = {}
        self.metadata: dict[str, dict] = {}
        self.listados: list[str] = []

    def escribir_nuevo(self, llave, contenido, *, tipo_contenido, metadata=None):
        n = 0
        while llave_con_sufijo(llave, n) in self.objetos:
            n += 1
        final = llave_con_sufijo(llave, n)
        self.objetos[final] = contenido
        self.metadata[final] = {"tipo": tipo_contenido, **(metadata or {})}
        return final

    def leer(self, llave):
        return self.objetos.get(llave)

    def existe(self, llave):
        return llave in self.objetos

    def listar(self, prefijo):
        self.listados.append(prefijo)
        return sorted(k for k in self.objetos if k.startswith(prefijo))


class LectorFalso:
    """Regresa respuestas programadas por URL; una Exception en la lista se lanza."""

    def __init__(self, respuestas: dict[str, list]):
        self.respuestas = {k: list(v) for k, v in respuestas.items()}
        self.llamadas: list[str] = []

    def __call__(self, url: str) -> bytes:
        self.llamadas.append(url)
        cola = self.respuestas[url]
        r = cola.pop(0) if len(cola) > 1 else cola[0]
        if isinstance(r, Exception):
            raise r
        return r


def reloj(*momentos: str):
    ms = [dt.datetime.fromisoformat(m).replace(tzinfo=dt.timezone.utc) for m in momentos]
    return lambda: ms.pop(0) if len(ms) > 1 else ms[0]


class ContextoFalso:
    def __init__(self, segundos: float):
        self.segundos = segundos

    def get_remaining_time_in_millis(self):
        return int(self.segundos * 1000)


class PruebasHandler(unittest.TestCase):
    def setUp(self):
        self.esc = EscritorFalso()
        self.esperas: list[float] = []
        lg = logging.getLogger("eslabon")
        lg.addHandler(logging.NullHandler())
        lg.propagate = False

    def correr(self, lector, rel, evento=None, contexto=None):
        return hd.ejecutar(
            evento if evento is not None else {"fuentes": [L.id]},
            contexto,
            escritor=self.esc,
            leer=lector,
            reloj=rel,
            dormir=self.esperas.append,
        )

    def datos(self, f=L):
        return sorted(k for k in self.esc.objetos if k.startswith(ar.prefijo_datos(f)))

    def manifiestos(self, f=L):
        ks = sorted(k for k in self.esc.objetos if k.startswith(ar.prefijo_manifiestos(f)))
        return [(k, json.loads(self.esc.objetos[k])) for k in ks]

    # ------------------------------------------------------------ casos felices

    def test_primera_corrida_guarda_crudo_gzip_con_sha_y_manifiesto(self):
        r = self.correr(LectorFalso({L.url: [V1]}), reloj("2026-10-22T14:00:05"))
        self.assertEqual(r["fallas"], 0)
        llave = "bronze/twse/t187ap05_L/fecha=2026-10-22/140005Z.json.gz"
        self.assertEqual(self.datos(), [llave])
        self.assertEqual(gzip.decompress(self.esc.objetos[llave]), V1)
        self.assertEqual(self.esc.metadata[llave]["sha256"], hashlib.sha256(V1).hexdigest())
        self.assertEqual(self.esc.metadata[llave]["tipo"], "application/gzip")
        (km, m), = self.manifiestos()
        self.assertEqual(km, "bronze/_manifiestos/twse/t187ap05_L/fecha=2026-10-22/140005Z.ok.json")
        self.assertIsNone(m["cambio_vs_anterior"])
        self.assertEqual((m["filas"], m["periodos"], m["archivo"]), (2, ["11509"], llave))
        self.assertEqual(m["ingested_at"], "2026-10-22T14:00:05Z")

    def test_mismo_dia_sin_cambio_no_duplica_pero_deja_manifiesto(self):
        lec = LectorFalso({L.url: [V1]})
        self.correr(lec, reloj("2026-10-22T02:00:00"))
        self.correr(lec, reloj("2026-10-22T14:00:00"))
        self.assertEqual(len(self.datos()), 1)
        ms = self.manifiestos()
        self.assertEqual(len(ms), 2)
        self.assertIs(ms[1][1]["cambio_vs_anterior"], False)
        self.assertTrue(ms[1][1]["reutilizado"])
        self.assertEqual(ms[1][1]["archivo"], ms[0][1]["archivo"])

    def test_cambio_mismo_dia_guarda_copia_nueva(self):
        self.correr(LectorFalso({L.url: [V1]}), reloj("2026-10-22T02:00:00"))
        self.correr(LectorFalso({L.url: [V2]}), reloj("2026-10-22T14:00:00"))
        self.assertEqual(len(self.datos()), 2)
        self.assertIs(self.manifiestos()[1][1]["cambio_vs_anterior"], True)

    def test_otro_dia_sin_cambio_guarda_copia_del_dia(self):
        lec = LectorFalso({L.url: [V1]})
        self.correr(lec, reloj("2026-10-22T14:00:00"))
        self.correr(lec, reloj("2026-10-23T02:00:00"))
        self.assertEqual(len(self.datos()), 2)
        self.assertIs(self.manifiestos()[1][1]["cambio_vs_anterior"], False)
        self.assertFalse(self.manifiestos()[1][1]["reutilizado"])

    def test_anterior_se_busca_en_meses_previos(self):
        self.correr(LectorFalso({L.url: [V1]}), reloj("2026-08-31T20:00:00"))
        self.correr(LectorFalso({L.url: [V2]}), reloj("2026-10-01T02:00:00"))
        self.assertIs(self.manifiestos()[1][1]["cambio_vs_anterior"], True)

    def test_mismo_segundo_agrega_sufijo(self):
        self.correr(LectorFalso({L.url: [V1]}), reloj("2026-10-22T14:00:00"))
        self.correr(LectorFalso({L.url: [V2]}), reloj("2026-10-22T14:00:00"))
        self.assertEqual(
            self.datos(),
            [
                "bronze/twse/t187ap05_L/fecha=2026-10-22/140000Z.json.gz",
                "bronze/twse/t187ap05_L/fecha=2026-10-22/140000Z_1.json.gz",
            ],
        )
        self.assertEqual(len(self.manifiestos()), 2)

    def test_todas_las_fuentes_por_defecto(self):
        lec = LectorFalso({f.url: [V1] for f in ar.FUENTES.values()})
        r = self.correr(lec, reloj("2026-10-22T14:00:00"), evento={})
        self.assertEqual((r["fuentes"], r["fallas"]), (4, 0))
        self.assertEqual(len(lec.llamadas), 4)

    # ------------------------------------------------------------ errores

    def test_falla_una_fuente_guarda_las_demas_y_lanza(self):
        lec = LectorFalso({L.url: [ar.ErrorHTTP("HTTP 404: Not Found", 404)], O.url: [V1]})
        with self.assertRaises(hd.FallaArchivador) as cm:
            self.correr(lec, reloj("2026-10-22T14:00:00"), evento={"fuentes": [L.id, O.id]})
        self.assertIn("HTTP 404", str(cm.exception))
        (km, m), = self.manifiestos(L)
        self.assertTrue(km.endswith(".error.json"))
        self.assertEqual(m["http_status"], 404)
        self.assertEqual(self.datos(L), [])
        self.assertEqual(len(self.datos(O)), 1)
        self.assertEqual(self.esperas, [])  # 404 no se reintenta

    def test_reintenta_5xx_y_luego_guarda(self):
        lec = LectorFalso({L.url: [ar.ErrorHTTP("HTTP 503", 503), ar.ErrorHTTP("sin respuesta", None), V1]})
        r = self.correr(lec, reloj("2026-10-22T14:00:00"))
        self.assertEqual(r["fallas"], 0)
        self.assertEqual(self.esperas, [2.0, 4.0])

    def test_respuesta_no_lista_es_error_y_no_se_guarda(self):
        lec = LectorFalso({L.url: [b'{"mensaje": "mantenimiento"}']})
        with self.assertRaises(hd.FallaArchivador):
            self.correr(lec, reloj("2026-10-22T14:00:00"))
        self.assertEqual(self.datos(), [])
        self.assertIn("ValueError", self.manifiestos()[0][1]["error"])

    def test_error_no_cuenta_como_anterior(self):
        self.correr(LectorFalso({L.url: [V1]}), reloj("2026-10-22T02:00:00"))
        with self.assertRaises(hd.FallaArchivador):
            self.correr(LectorFalso({L.url: [b"[]"]}), reloj("2026-10-22T08:00:00"))
        self.correr(LectorFalso({L.url: [V1]}), reloj("2026-10-22T14:00:00"))
        m = self.manifiestos()[-1][1]
        self.assertIs(m["cambio_vs_anterior"], False)
        self.assertTrue(m["reutilizado"])

    def test_sin_tiempo_no_descarga(self):
        lec = LectorFalso({L.url: [V1]})
        with self.assertRaises(hd.FallaArchivador):
            self.correr(lec, reloj("2026-10-22T14:00:00"), contexto=ContextoFalso(10))
        self.assertEqual(lec.llamadas, [])
        self.assertIn("SinTiempo", self.manifiestos()[0][1]["error"])

    def test_sin_tiempo_para_reintentar(self):
        lec = LectorFalso({L.url: [ar.ErrorHTTP("HTTP 503", 503), V1]})
        with self.assertRaises(hd.FallaArchivador):
            self.correr(lec, reloj("2026-10-22T14:00:00"), contexto=ContextoFalso(26))
        self.assertEqual(len(lec.llamadas), 1)
        self.assertEqual(self.esperas, [])

    def test_evento_con_fuente_desconocida(self):
        with self.assertRaises(ValueError):
            self.correr(LectorFalso({}), reloj("2026-10-22T14:00:00"), evento={"fuentes": ["otra"]})
        with self.assertRaises(ValueError):
            self.correr(LectorFalso({}), reloj("2026-10-22T14:00:00"), evento={"fuentes": "twse_t187ap05_L"})

    def test_handler_usa_s3_con_el_bucket_del_entorno(self):
        with mock.patch.dict(os.environ, {"ESLABON_BUCKET_BRONZE": "bucket-prueba"}), mock.patch.object(
            hd, "EscritorS3", return_value=self.esc
        ) as fabrica, mock.patch.object(ar, "leer_http", LectorFalso({L.url: [V1]})):
            r = hd.handler({"fuentes": [L.id]}, ContextoFalso(120))
        fabrica.assert_called_once_with("bucket-prueba")
        self.assertEqual(r["fallas"], 0)
        self.assertEqual(len(self.datos()), 1)


if __name__ == "__main__":
    unittest.main()
