"""Pruebas del archivador de Taiwán con un lector falso (sin red).

Correr con:
    .venv\\Scripts\\python.exe -I -m unittest discover -s scripts\\archivar
"""

from __future__ import annotations

import datetime as dt
import gzip
import json
import logging
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I no agrega la carpeta del script

import taiwan_ingresos as ti  # noqa: E402

URL_A = "https://ejemplo.invalid/t187ap05_L"
URL_B = "https://ejemplo.invalid/t187ap05_O"


def cuerpo(*filas: tuple[str, str, str]) -> bytes:
    datos = [{"資料年月": per, "公司代號": cod, "營業收入-當月營收": rev} for per, cod, rev in filas]
    return json.dumps(datos, ensure_ascii=False).encode("utf-8")


V1 = cuerpo(("11509", "2330", "511857399"), ("11509", "2303", "25350431"))
V2 = cuerpo(("11509", "2330", "511857399"), ("11509", "2303", "25350432"))  # corrección


class LectorFalso:
    """Regresa respuestas programadas por URL; una Exception en la lista se lanza."""

    def __init__(self, respuestas: dict[str, list]):
        self.respuestas = {k: list(v) for k, v in respuestas.items()}
        self.llamadas: list[str] = []

    def __call__(self, url: str) -> bytes:
        self.llamadas.append(url)
        r = self.respuestas[url].pop(0) if len(self.respuestas[url]) > 1 else self.respuestas[url][0]
        if isinstance(r, Exception):
            raise r
        return r


class Reloj:
    def __init__(self, *momentos: str):
        self.momentos = [dt.datetime.fromisoformat(m).replace(tzinfo=dt.timezone.utc) for m in momentos]

    def __call__(self) -> dt.datetime:
        return self.momentos.pop(0) if len(self.momentos) > 1 else self.momentos[0]


class PruebasArchivador(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name) / "taiwan"
        self.esperas: list[float] = []
        logging.getLogger("archivador_taiwan").addHandler(logging.NullHandler())
        logging.getLogger("archivador_taiwan").propagate = False

    def tearDown(self):
        self._tmp.cleanup()

    def correr(self, lector, reloj, fuentes=None):
        return ti.correr(self.base, fuentes or {"twse_L": URL_A}, leer=lector, reloj=reloj, dormir=self.esperas.append)

    def manifiesto(self) -> list[dict]:
        p = self.base / "manifiesto.jsonl"
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]

    def archivos(self, fuente="twse_L") -> list[Path]:
        return sorted((self.base / fuente).rglob("*.json.gz"))

    def test_guarda_crudo_en_particion_y_manifiesto(self):
        rc = self.correr(LectorFalso({URL_A: [V1]}), Reloj("2026-10-21T14:00:05"))
        self.assertEqual(rc, 0)
        arch = self.archivos()
        self.assertEqual(len(arch), 1)
        self.assertEqual(arch[0].relative_to(self.base).as_posix(), "twse_L/fecha=2026-10-21/140005Z.json.gz")
        self.assertEqual(gzip.decompress(arch[0].read_bytes()), V1)  # crudo, byte por byte
        (reg,) = self.manifiesto()
        self.assertEqual(reg["ingested_at"], "2026-10-21T14:00:05Z")
        self.assertEqual(reg["fuente"], "twse_L")
        self.assertEqual(reg["url"], URL_A)
        self.assertEqual(reg["http_status"], 200)
        self.assertEqual(reg["bytes"], len(V1))
        self.assertEqual(len(reg["sha256"]), 64)
        self.assertEqual(reg["filas"], 2)
        self.assertEqual(reg["periodos"], ["11509"])
        self.assertIsNone(reg["cambio_vs_anterior"])  # no hay anterior
        self.assertIsNone(reg["error"])
        self.assertEqual(reg["archivo"], "twse_L/fecha=2026-10-21/140005Z.json.gz")

    def test_no_sobrescribe_misma_hora(self):
        # Mismo segundo, contenido distinto: el segundo archivo lleva sufijo y el primero queda intacto.
        reloj = Reloj("2026-10-21T14:00:05")
        self.correr(LectorFalso({URL_A: [V1]}), reloj)
        self.correr(LectorFalso({URL_A: [V2]}), reloj)
        arch = self.archivos()
        self.assertEqual([a.name for a in arch], ["140005Z.json.gz", "140005Z_1.json.gz"])
        self.assertEqual(gzip.decompress(arch[0].read_bytes()), V1)
        self.assertEqual(gzip.decompress(arch[1].read_bytes()), V2)
        self.assertFalse(list(self.base.rglob("*.tmp")))

    def test_sin_cambio_es_idempotente(self):
        lector = LectorFalso({URL_A: [V1]})
        self.correr(lector, Reloj("2026-10-21T14:00:00"))
        self.correr(lector, Reloj("2026-10-21T15:00:00"))
        self.assertEqual(len(self.archivos()), 1)  # no duplica la misma foto el mismo día
        r1, r2 = self.manifiesto()
        self.assertFalse(r2["cambio_vs_anterior"])
        self.assertEqual(r2["sha256"], r1["sha256"])
        self.assertEqual(r2["archivo"], r1["archivo"])  # la observación queda en el manifiesto

    def test_sin_cambio_otro_dia_guarda_copia_del_dia(self):
        lector = LectorFalso({URL_A: [V1]})
        self.correr(lector, Reloj("2026-10-21T14:00:00"))
        self.correr(lector, Reloj("2026-10-22T02:00:00"))
        self.assertEqual(len(self.archivos()), 2)
        self.assertFalse(self.manifiesto()[1]["cambio_vs_anterior"])

    def test_detecta_cambio(self):
        self.correr(LectorFalso({URL_A: [V1]}), Reloj("2026-10-21T14:00:00"))
        self.correr(LectorFalso({URL_A: [V2]}), Reloj("2026-10-22T02:00:00"))
        r1, r2 = self.manifiesto()
        self.assertTrue(r2["cambio_vs_anterior"])
        self.assertNotEqual(r1["sha256"], r2["sha256"])

    def test_error_http_no_guarda_y_sale_distinto_de_cero(self):
        lector = LectorFalso({URL_A: [ti.ErrorHTTP("HTTP 404: Not Found", 404)], URL_B: [V1]})
        rc = self.correr(lector, Reloj("2026-10-21T14:00:00"), {"twse_L": URL_A, "tpex_O": URL_B})
        self.assertEqual(rc, 1)
        self.assertEqual(lector.llamadas.count(URL_A), 1)  # 404 no se reintenta
        self.assertEqual(self.archivos("twse_L"), [])
        self.assertEqual(len(self.archivos("tpex_O")), 1)  # las demás fuentes siguen
        malo, bueno = self.manifiesto()
        self.assertEqual(malo["http_status"], 404)
        self.assertIn("404", malo["error"])
        self.assertIsNone(malo["archivo"])
        self.assertIsNone(bueno["error"])

    def test_reintenta_5xx_con_espera_exponencial(self):
        e = ti.ErrorHTTP("HTTP 503", 503)
        lector = LectorFalso({URL_A: [e, e, e, V1]})
        rc = self.correr(lector, Reloj("2026-10-21T14:00:00"))
        self.assertEqual(rc, 0)
        self.assertEqual(self.esperas, [2.0, 4.0, 8.0])
        self.assertEqual(len(lector.llamadas), 4)

    def test_agota_reintentos(self):
        lector = LectorFalso({URL_A: [ti.ErrorHTTP("sin respuesta: timeout", None)]})
        rc = self.correr(lector, Reloj("2026-10-21T14:00:00"))
        self.assertEqual(rc, 1)
        self.assertEqual(len(lector.llamadas), 4)  # 1 intento + 3 reintentos
        (reg,) = self.manifiesto()
        self.assertIsNone(reg["http_status"])
        self.assertIn("timeout", reg["error"])

    def test_respuesta_no_json_o_vacia_es_error(self):
        for malo in (b"<html>mantenimiento</html>", b"[]", b'{"a": 1}'):
            with self.subTest(malo=malo):
                rc = self.correr(LectorFalso({URL_A: [malo]}), Reloj("2026-10-21T14:00:00"))
                self.assertEqual(rc, 1)
                reg = self.manifiesto()[-1]
                self.assertEqual(reg["http_status"], 200)
                self.assertEqual(reg["bytes"], len(malo))
                self.assertIsNotNone(reg["error"])
        self.assertEqual(self.archivos(), [])

    def test_error_no_rompe_comparacion_con_anterior(self):
        self.correr(LectorFalso({URL_A: [V1]}), Reloj("2026-10-21T14:00:00"))
        self.correr(LectorFalso({URL_A: [ti.ErrorHTTP("HTTP 500", 500)]}), Reloj("2026-10-21T15:00:00"))
        self.correr(LectorFalso({URL_A: [V1]}), Reloj("2026-10-21T16:00:00"))
        self.assertFalse(self.manifiesto()[-1]["cambio_vs_anterior"])  # compara contra el último bueno


if __name__ == "__main__":
    unittest.main()
