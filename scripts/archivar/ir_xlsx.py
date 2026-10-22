"""Lector mínimo de .xlsx con biblioteca estándar (zipfile + xml), sin evaluar fórmulas ni macros.

Devuelve, por hoja, un dict {(fila, columna): valor} con fila/columna base 1. Los valores son str o float
(se usa el valor guardado en caché de la celda; si es fórmula sin caché queda None).
Uso de prueba: python -I ir_xlsx.py ARCHIVO.xlsx [--max-filas N]
"""

from __future__ import annotations

import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
_LIMITE = 50_000_000  # bytes descomprimidos por parte: defensa contra zip bomb


def _leer(z: zipfile.ZipFile, nombre: str) -> bytes:
    info = z.getinfo(nombre)
    if info.file_size > _LIMITE:
        raise ValueError(f"parte {nombre} demasiado grande ({info.file_size} bytes)")
    return z.read(nombre)


def _col(ref: str) -> tuple[int, int]:
    m = re.match(r"([A-Z]+)(\d+)", ref)
    if not m:
        raise ValueError(ref)
    c = 0
    for ch in m.group(1):
        c = c * 26 + ord(ch) - 64
    return int(m.group(2)), c


def leer_xlsx(ruta: Path) -> dict[str, dict[tuple[int, int], object]]:
    with zipfile.ZipFile(ruta) as z:
        nombres = set(z.namelist())
        compartidas: list[str] = []
        if "xl/sharedStrings.xml" in nombres:
            for si in ET.fromstring(_leer(z, "xl/sharedStrings.xml")).findall("m:si", NS):
                compartidas.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
        libro = ET.fromstring(_leer(z, "xl/workbook.xml"))
        rels = ET.fromstring(_leer(z, "xl/_rels/workbook.xml.rels"))
        destino = {r.get("Id"): r.get("Target") for r in rels}
        hojas: dict[str, dict[tuple[int, int], object]] = {}
        for h in libro.find("m:sheets", NS):
            rid = h.get(f"{{{NS['r']}}}id")
            t = destino[rid].lstrip("/")
            parte = t if t.startswith("xl/") else "xl/" + t
            celdas: dict[tuple[int, int], object] = {}
            for c in ET.fromstring(_leer(z, parte)).iter(f"{{{NS['m']}}}c"):
                tipo = c.get("t")
                v = c.find("m:v", NS)
                if tipo == "inlineStr":
                    val: object = "".join(x.text or "" for x in c.iter(f"{{{NS['m']}}}t"))
                elif v is None or v.text is None:
                    continue
                elif tipo == "s":
                    val = compartidas[int(v.text)]
                elif tipo in ("str", "e"):
                    val = v.text
                elif tipo == "b":
                    val = v.text == "1"
                else:
                    try:
                        val = float(v.text)
                    except ValueError:
                        val = v.text
                celdas[_col(c.get("r"))] = val
            hojas[h.get("name")] = celdas
        return hojas


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ruta = Path(sys.argv[1])
    maxf = int(sys.argv[sys.argv.index("--max-filas") + 1]) if "--max-filas" in sys.argv else 60
    for nombre, celdas in leer_xlsx(ruta).items():
        print(f"== hoja {nombre!r}: {len(celdas)} celdas")
        filas = sorted({f for f, _ in celdas})
        for f in filas[:maxf]:
            fila = {c: v for (ff, c), v in celdas.items() if ff == f}
            print(f, [fila[c] for c in sorted(fila)][:30])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
