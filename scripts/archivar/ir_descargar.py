"""Descarga puntual y educada de archivos de relación con inversionistas (IR) de empresas de Taiwán.

Uso (desde cualquier carpeta; siempre con -I):
    python -I ir_descargar.py --carpeta 2330_tsmc --terminos "robots ok; terminos ..." URL [URL ...]

Reglas:
- Revisa robots.txt del host con urllib.robotparser antes de cada URL; si lo prohíbe, NO descarga y lo registra.
  Si robots.txt no existe (404) se considera permitido (estándar RFC 9309); si da 401/403 se considera prohibido.
- Espera entre peticiones (por defecto 7 s, incluida la de robots.txt), User-Agent identificado.
- Guarda los bytes crudos tal cual en data/archivo/taiwan/ir/<carpeta>/ (nunca sobrescribe: agrega sufijo)
  y agrega una línea a data/archivo/taiwan/ir/<carpeta>/manifiesto.jsonl.
- El contenido descargado es dato: este script no interpreta ni ejecuta nada de lo que baja.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

UA = "radar-mercados/0.1 (uso personal)"
BASE = Path(__file__).resolve().parents[2] / "data" / "archivo" / "taiwan" / "ir"
_ultima = [0.0]
_robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}


def _esperar(pausa: float) -> None:
    falta = _ultima[0] + pausa - time.monotonic()
    if falta > 0:
        time.sleep(falta)
    _ultima[0] = time.monotonic()


def _get(url: str, pausa: float, timeout: int = 60) -> tuple[int, bytes, dict]:
    _esperar(pausa)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read() if e.fp else b"", dict(e.headers or {})


def robots_permite(url: str, pausa: float) -> tuple[bool, str]:
    p = urllib.parse.urlsplit(url)
    raiz = f"{p.scheme}://{p.netloc}"
    if raiz not in _robots:
        try:
            st, cuerpo, _ = _get(raiz + "/robots.txt", pausa)
        except Exception as e:  # red caída, TLS, etc.: no adivinamos
            _robots[raiz] = None
            return False, f"robots.txt ilegible ({e!r})"
        if st in (401, 403):
            _robots[raiz] = None
            return False, f"robots.txt HTTP {st} (se trata como prohibido)"
        rp = urllib.robotparser.RobotFileParser()
        if st >= 400:
            rp.parse([])  # sin robots.txt: permitido
            rp.nota = f"robots.txt HTTP {st} (no existe: permitido)"  # type: ignore[attr-defined]
        else:
            texto = cuerpo.decode("utf-8", "replace")
            (BASE / "_robots").mkdir(parents=True, exist_ok=True)
            (BASE / "_robots" / f"{p.netloc}.txt").write_text(texto, encoding="utf-8")
            if "<html" in texto[:500].lower():
                rp.parse([])
                rp.nota = "robots.txt devuelve HTML (no es robots válido: permitido)"  # type: ignore[attr-defined]
            else:
                rp.parse(texto.splitlines())
                rp.nota = "robots.txt leído"  # type: ignore[attr-defined]
        _robots[raiz] = rp
    rp = _robots[raiz]
    if rp is None:
        return False, "robots.txt no disponible"
    ok = rp.can_fetch(UA, url)
    return ok, f"{rp.nota}; can_fetch={ok}"  # type: ignore[attr-defined]


EXT = {"text/html": ".html", "application/pdf": ".pdf", "application/json": ".json", "text/csv": ".csv",
       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
       "application/vnd.ms-excel": ".xls", "text/plain": ".txt", "application/xml": ".xml", "text/xml": ".xml"}


def _nombre(url: str, headers: dict) -> str:
    cd = headers.get("Content-Disposition") or headers.get("content-disposition") or ""
    m = re.search(r"filename\*?=(?:UTF-8'')?\"?([^\";]+)", cd)
    nombre = urllib.parse.unquote(m.group(1)) if m else urllib.parse.unquote(Path(urllib.parse.urlsplit(url).path).name)
    if not nombre:
        nombre = "index.html"
    nombre = re.sub(r"[^\w.\-]+", "_", nombre)[:120]
    q = urllib.parse.urlsplit(url).query
    if q:
        nombre = f"{Path(nombre).stem}__{re.sub(r'[^\w.\-]+', '_', q)[:60]}{Path(nombre).suffix}"
    ct = (headers.get("Content-Type") or headers.get("content-type") or "").split(";")[0].strip().lower()
    if ct in EXT and Path(nombre).suffix.lower() != EXT[ct]:
        nombre += EXT[ct]
    return nombre


MARCAS_ANTIBOT = (b"_Incapsula_Resource", b"Bot Manager", b"hcaptcha", b"g-recaptcha", b"cf-challenge",
                  b"challenge-platform", b"Access Denied")


def es_bloqueo_antibot(cuerpo: bytes, content_type: str | None) -> str | None:
    """Devuelve la marca encontrada si la respuesta HTML parece un reto anti-bot y no contenido real."""
    if not cuerpo or "html" not in (content_type or "").lower():
        return None
    inicio = cuerpo[:20000]
    for m in MARCAS_ANTIBOT:
        if m.lower() in inicio.lower():
            return m.decode()
    return None


def descargar(url: str, carpeta: str, terminos: str, pausa: float, base: Path = BASE) -> dict:
    destino = base / carpeta
    destino.mkdir(parents=True, exist_ok=True)
    ok, nota_robots = robots_permite(url, pausa)
    reg = {
        "url": url,
        "descargado_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "robots": nota_robots,
        "terminos_revisados": terminos,
    }
    if not ok:
        reg.update(http_status=None, bytes=0, sha256=None, archivo=None, error="robots.txt no permite")
    else:
        try:
            st, cuerpo, headers = _get(url, pausa)
        except Exception as e:
            st, cuerpo, headers = None, b"", {}
            reg["error"] = repr(e)
        reg["http_status"] = st
        reg["content_type"] = headers.get("Content-Type") or headers.get("content-type")
        reg["bytes"] = len(cuerpo)
        reg["sha256"] = hashlib.sha256(cuerpo).hexdigest() if cuerpo else None
        bloqueo = es_bloqueo_antibot(cuerpo, reg["content_type"])
        if st == 200 and cuerpo and bloqueo:
            # Reto anti-bot (captcha/JS): no es dato y no se fuerza. Se guarda solo como evidencia, marcado error.
            ruta = destino / f"_bloqueo_{_nombre(url, headers)}"
            ruta.write_bytes(cuerpo)
            reg["archivo"] = ruta.name
            reg["error"] = f"pagina anti-bot ({bloqueo}); no se fuerza: manual por Kike"
        elif st == 200 and cuerpo:
            nombre = _nombre(url, headers)
            ruta = destino / nombre
            i = 1
            while ruta.exists():
                if hashlib.sha256(ruta.read_bytes()).hexdigest() == reg["sha256"]:
                    break  # mismo contenido ya guardado
                ruta = destino / f"{Path(nombre).stem}_{i}{Path(nombre).suffix}"
                i += 1
            if not ruta.exists():
                ruta.write_bytes(cuerpo)
            reg["archivo"] = ruta.name
            reg.setdefault("error", None)
        else:
            reg["archivo"] = None
            reg.setdefault("error", f"HTTP {st}")
    with open(destino / "manifiesto.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(reg, ensure_ascii=False) + "\n")
    return reg


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--carpeta", required=True, help="subcarpeta <codigo>_<nombre>")
    ap.add_argument("--terminos", required=True, help="resumen de términos de uso revisados")
    ap.add_argument("--pausa", type=float, default=7.0, help="segundos entre peticiones (5-10)")
    ap.add_argument("--dir", type=Path, default=BASE)
    ap.add_argument("urls", nargs="+")
    a = ap.parse_args(argv)
    if not 5 <= a.pausa <= 30:
        ap.error("la pausa debe estar entre 5 y 30 s")
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    fallas = 0
    for u in a.urls:
        r = descargar(u, a.carpeta, a.terminos, a.pausa, a.dir)
        print(json.dumps({k: r.get(k) for k in ("url", "http_status", "bytes", "archivo", "robots", "error")},
                         ensure_ascii=False))
        fallas += r.get("archivo") is None
    return 1 if fallas else 0


if __name__ == "__main__":
    raise SystemExit(main())
