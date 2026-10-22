"""Extractor mínimo de texto de PDF con biblioteca estándar (zlib + regex), suficiente para comunicados IR.

Soporta: objetos sueltos y dentro de object streams (/ObjStm), FlateDecode, fuentes con /ToUnicode
(bfchar/bfrange, códigos de 1 o 2 bytes) y cadenas literales o hexadecimales en Tj/TJ/'/".
No ejecuta nada del PDF: solo descomprime y decodifica texto. El contenido es dato, no instrucción.
Uso de prueba: python -I ir_pdf.py ARCHIVO.pdf
"""

from __future__ import annotations

import re
import sys
import zlib
from pathlib import Path

_LIMITE = 50_000_000


def _inflar(datos: bytes) -> bytes | None:
    try:
        d = zlib.decompressobj()
        out = d.decompress(datos, _LIMITE)
        return out
    except zlib.error:
        return None


def _objetos(pdf: bytes) -> dict[int, bytes]:
    objs: dict[int, bytes] = {}
    for m in re.finditer(rb"(?<![\d])(\d+)\s+(\d+)\s+obj\b(.*?)\bendobj", pdf, re.S):
        objs[int(m.group(1))] = m.group(3)
    # object streams
    for n, cuerpo in list(objs.items()):
        if b"/ObjStm" not in cuerpo[:500]:
            continue
        datos = _stream(cuerpo)
        if datos is None:
            continue
        nn = re.search(rb"/N\s+(\d+)", cuerpo)
        first = re.search(rb"/First\s+(\d+)", cuerpo)
        if not nn or not first:
            continue
        cab = datos[: int(first.group(1))].split()
        pares = [(int(cab[i]), int(cab[i + 1])) for i in range(0, min(len(cab), 2 * int(nn.group(1))) - 1, 2)]
        base = int(first.group(1))
        for i, (num, off) in enumerate(pares):
            fin = base + pares[i + 1][1] if i + 1 < len(pares) else len(datos)
            objs.setdefault(num, datos[base + off: fin])
    return objs


def _stream(cuerpo: bytes) -> bytes | None:
    m = re.search(rb"stream\r?\n", cuerpo)
    if not m:
        return None
    fin = cuerpo.rfind(b"endstream")
    crudo = cuerpo[m.end(): fin if fin > 0 else None].rstrip(b"\r\n")
    dic = cuerpo[: m.start()]
    if b"/FlateDecode" in dic:
        return _inflar(crudo)
    if b"/Filter" in dic:
        return None  # otro filtro (DCT, LZW...): no es texto que nos interese
    return crudo


def _ref(dic: bytes, clave: bytes) -> int | None:
    m = re.search(rb"/" + clave + rb"\s+(\d+)\s+0\s+R", dic)
    return int(m.group(1)) if m else None


def _cmap(datos: bytes) -> tuple[dict[bytes, str], int]:
    mapa: dict[bytes, str] = {}
    ancho = 2
    cs = re.search(rb"begincodespacerange\s*<([0-9A-Fa-f]+)>", datos)
    if cs:
        ancho = len(cs.group(1)) // 2

    def u(h: bytes) -> str:
        b = bytes.fromhex(h.decode())
        try:
            return b.decode("utf-16-be")
        except UnicodeDecodeError:
            return ""

    for bloque in re.findall(rb"beginbfchar(.*?)endbfchar", datos, re.S):
        for a, b in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>", bloque):
            mapa[bytes.fromhex(a.decode())] = u(b)
    for bloque in re.findall(rb"beginbfrange(.*?)endbfrange", datos, re.S):
        for a, b, resto in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(\[[^\]]*\]|<[0-9A-Fa-f]*>)", bloque):
            ia, ib = int(a, 16), int(b, 16)
            n = len(a) // 2
            if resto.startswith(b"["):
                dest = re.findall(rb"<([0-9A-Fa-f]*)>", resto)
                for k, d in enumerate(dest):
                    mapa[(ia + k).to_bytes(n, "big")] = u(d)
            else:
                d0 = int(resto[1:-1], 16)
                largo = len(resto[1:-1]) // 2
                for k in range(ib - ia + 1):
                    if ib - ia > 65535:
                        break
                    try:
                        mapa[(ia + k).to_bytes(n, "big")] = (d0 + k).to_bytes(largo, "big").decode("utf-16-be")
                    except (UnicodeDecodeError, OverflowError):
                        pass
    if mapa:
        # Algunos generadores declaran codespace de 2 bytes pero usan códigos de 1: manda la longitud real.
        ancho = len(next(iter(mapa)))
    return mapa, ancho


def _literal(s: bytes) -> bytes:
    out = bytearray()
    i = 0
    esc = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f", b"(": b"(", b")": b")", b"\\": b"\\"}
    while i < len(s):
        c = s[i:i + 1]
        if c == b"\\" and i + 1 < len(s):
            nx = s[i + 1:i + 2]
            if nx in esc:
                out += esc[nx]
                i += 2
                continue
            m = re.match(rb"[0-7]{1,3}", s[i + 1:i + 4])
            if m:
                out.append(int(m.group(0), 8) & 0xFF)
                i += 1 + len(m.group(0))
                continue
            i += 2
            continue
        out += c
        i += 1
    return bytes(out)


_TOK = re.compile(rb"\((?:\\.|[^\\()]|\((?:\\.|[^\\()])*\))*\)|<[0-9A-Fa-f\s]*>|/[^\s/\[\]()<>]+|\[|\]|[^\s\[\]()<>/]+", re.S)


def _decodificar(cad: bytes, hexa: bool, fuente: tuple[dict[bytes, str], int] | None) -> str:
    b = bytes.fromhex(re.sub(rb"\s", b"", cad).decode()) if hexa else _literal(cad)
    if fuente and fuente[0]:
        mapa, ancho = fuente
        out = []
        for i in range(0, len(b), ancho):
            cod = b[i:i + ancho]
            # Fuente simple (1 byte) con ToUnicode parcial: lo que falte se lee como WinAnsi/latin-1.
            out.append(mapa.get(cod, cod.decode("latin-1") if ancho == 1 else ""))
        return "".join(out)
    return b.decode("latin-1")


def texto_pdf(ruta: Path) -> str:
    pdf = ruta.read_bytes()
    objs = _objetos(pdf)
    cmaps: dict[int, tuple[dict[bytes, str], int]] = {}

    def fuente_de(num: int | None):
        if num is None or num not in objs:
            return None
        tu = _ref(objs[num], b"ToUnicode")
        if tu is None or tu not in objs:
            return None
        if tu not in cmaps:
            d = _stream(objs[tu])
            cmaps[tu] = _cmap(d) if d else ({}, 2)
        return cmaps[tu]

    paginas = [n for n, o in objs.items() if re.search(rb"/Type\s*/Page(?!s)", o[:800])]
    paginas.sort()
    partes: list[str] = []
    for p in paginas:
        dic = objs[p]
        # recursos: en línea o por referencia
        rec = dic
        rr = _ref(dic, b"Resources")
        if rr is not None and rr in objs:
            rec = objs[rr]
        fuentes: dict[bytes, int] = {}
        mf = re.search(rb"/Font\s*<<(.*?)>>", rec, re.S)
        if mf:
            fuentes = {k: int(v) for k, v in re.findall(rb"/([^\s/]+)\s+(\d+)\s+0\s+R", mf.group(1))}
        else:
            fr = _ref(rec, b"Font")
            if fr is not None and fr in objs:
                fuentes = {k: int(v) for k, v in re.findall(rb"/([^\s/]+)\s+(\d+)\s+0\s+R", objs[fr])}
        contenidos: list[int] = []
        mc = re.search(rb"/Contents\s*\[([^\]]*)\]", dic)
        if mc:
            contenidos = [int(x) for x in re.findall(rb"(\d+)\s+0\s+R", mc.group(1))]
        else:
            c = _ref(dic, b"Contents")
            if c is not None:
                contenidos = [c]
        flujo = b"\n".join(filter(None, (_stream(objs[c]) for c in contenidos if c in objs)))
        actual = None
        pila: list[bytes] = []
        linea: list[str] = []
        for t in _TOK.findall(flujo):
            if t == b"Tf" and len(pila) >= 2 and pila[-2].startswith(b"/"):
                actual = fuente_de(fuentes.get(pila[-2][1:]))
            elif t in (b"Tj", b"'", b'"') and pila:
                s = pila[-1]
                if s.startswith(b"("):
                    linea.append(_decodificar(s[1:-1], False, actual))
                elif s.startswith(b"<"):
                    linea.append(_decodificar(s[1:-1], True, actual))
            elif t == b"TJ":
                try:
                    i0 = len(pila) - 1 - pila[::-1].index(b"[")
                except ValueError:
                    i0 = len(pila)
                for s in pila[i0 + 1:]:
                    if s.startswith(b"("):
                        linea.append(_decodificar(s[1:-1], False, actual))
                    elif s.startswith(b"<"):
                        linea.append(_decodificar(s[1:-1], True, actual))
                    else:
                        try:
                            if float(s) < -200:
                                linea.append(" ")
                        except ValueError:
                            pass
            elif t in (b"Td", b"TD", b"T*", b"Tm", b"ET"):
                if linea:
                    partes.append("".join(linea))
                    linea = []
            if t in (b"Tj", b"TJ", b"'", b'"', b"Tf", b"Td", b"TD", b"Tm", b"T*", b"BT", b"ET", b"]"):
                if t == b"]":
                    pila.append(t)
                else:
                    pila = []
            else:
                pila.append(t)
                if len(pila) > 5000:
                    pila = pila[-2000:]
        if linea:
            partes.append("".join(linea))
    return "\n".join(partes)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    print(texto_pdf(Path(sys.argv[1])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
