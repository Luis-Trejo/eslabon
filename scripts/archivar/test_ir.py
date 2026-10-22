"""Pruebas de las utilidades de la historia IR (sin red). Correr:
python -I -m unittest discover -s C:\\Dev\\radar-mercados\\scripts\\archivar
"""

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ir_descargar  # noqa: E402
import ir_normalizar as n  # noqa: E402
import ir_pdf  # noqa: E402
import ir_xlsx  # noqa: E402


class TestAvailable(unittest.TestCase):
    def test_dia10_habil(self):
        # sep-2025 -> 10-oct-2025 es feriado nacional (viernes) -> lunes 13
        self.assertEqual(n.available_conservador("2025-09")[0], "2025-10-13T23:59:59+08:00")
        # sep-2026 -> 10-oct-2026 sábado -> lunes 12 (Delta publicó justo el 12)
        self.assertEqual(n.available_conservador("2026-09")[0], "2026-10-12T23:59:59+08:00")
        # dic -> enero del año siguiente
        self.assertEqual(n.available_conservador("2025-12")[0], "2026-01-12T23:59:59+08:00")

    def test_holguras(self):
        self.assertEqual(n.available_conservador("2024-01")[0], "2024-02-20T23:59:59+08:00")
        f, regla = n.available_conservador("2022-08")
        self.assertEqual(f, "2022-09-15T23:59:59+08:00")
        self.assertIn("dia15", regla)


class TestUtil(unittest.TestCase):
    def test_num(self):
        self.assertEqual(n.num("1,158,633"), 1158633)
        self.assertEqual(n.num("&nbsp;43,220&nbsp;"), 43220)
        self.assertIsNone(n.num(""))
        self.assertIsNone(n.num("-"))

    def test_antibot(self):
        self.assertTrue(ir_descargar.es_bloqueo_antibot(b"<html><script src='/_Incapsula_Resource?x'>", "text/html"))
        self.assertIsNone(ir_descargar.es_bloqueo_antibot(b"<html><table>datos</table>", "text/html"))
        self.assertIsNone(ir_descargar.es_bloqueo_antibot(b"%PDF hcaptcha", "application/pdf"))

    def test_nombre(self):
        self.assertEqual(ir_descargar._nombre("https://x.com/a/b?year=2012", {"Content-Type": "text/html"}),
                         "b__year_2012.html")


class TestXlsx(unittest.TestCase):
    def test_lector(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "t.xlsx"
            with zipfile.ZipFile(ruta, "w") as z:
                z.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="H" sheetId="1" r:id="rId1"/></sheets></workbook>')
                z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
                z.writestr("xl/sharedStrings.xml", '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>Total</t></si></sst>')
                z.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="AB1"><v>12.5</v></c></row></sheetData></worksheet>')
            h = ir_xlsx.leer_xlsx(ruta)["H"]
            self.assertEqual(h[(1, 1)], "Total")
            self.assertEqual(h[(1, 28)], 12.5)


class TestPdf(unittest.TestCase):
    def test_cmap_ancho_real(self):
        # codespace de 2 bytes pero códigos de 1: debe usar 1
        cm = b"begincodespacerange <0000> <FFFF> endcodespacerange 1 beginbfchar <31> <0031> endbfchar"
        mapa, ancho = ir_pdf._cmap(cm)
        self.assertEqual(ancho, 1)
        self.assertEqual(ir_pdf._decodificar(b"3141", True, (mapa, ancho)), "1A")

    def test_bfrange(self):
        cm = b"beginbfrange <0010> <0012> <0041> endbfrange"
        mapa, ancho = ir_pdf._cmap(cm)
        self.assertEqual(ancho, 2)
        self.assertEqual(ir_pdf._decodificar(b"001000110012", True, (mapa, ancho)), "ABC")


if __name__ == "__main__":
    unittest.main()
