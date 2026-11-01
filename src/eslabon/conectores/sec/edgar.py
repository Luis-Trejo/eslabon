"""Formatos de SEC EDGAR: lo común al conector, a silver y al experimento F01. Solo biblioteca estándar, sin red.

Hora oficial de un filing (D-027): `<ACCEPTANCE-DATETIME>` del encabezado, hora del Este según la especificación ("Time
(EST) at which the submission was accepted by EDGAR", PDS Dissemination Spec,
https://www.sec.gov/files/info/edgar/pdsdissemspec072213.pdf). El `acceptanceDateTime` del JSON de submissions se
guarda solo como referencia: la SEC lo ha servido con valores distintos para el mismo filing (L-029).

Formatos reales revisados el 2026-11-01 (docs/investigacion/21-sec-banxico-openfigi.md):

- `<accn>.hdr.sgml`: etiquetas (`<FILING-DATE>20261013`, `<TYPE>4/A`, `<CONFORMED-NAME>...`, `<CIK>...`).
- `<accn>.txt` (envío completo): `FILED AS OF DATE:`, `CONFORMED SUBMISSION TYPE:`, `COMPANY CONFORMED NAME:`,
  `CENTRAL INDEX KEY:`, y el Form 4 entre `<XML>` y `</XML>`. La misma `<ACCEPTANCE-DATETIME>` en ambos.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

TZ_NY = ZoneInfo("America/New_York")
URL_TICKERS = "https://www.sec.gov/files/company_tickers_exchange.json"
URL_SUBMISSIONS = "https://data.sec.gov/submissions/"
URL_FACTS = "https://data.sec.gov/api/xbrl/companyfacts/"
URL_ARCHIVOS = "https://www.sec.gov/Archives/edgar/data/"

FORMAS_ENCABEZADO = frozenset({"10-K", "10-K/A", "10-KT", "10-KT/A", "10-Q", "10-Q/A", "8-K", "8-K/A", "20-F", "20-F/A",
                               "40-F", "40-F/A", "6-K", "6-K/A"})
FORMAS_4 = frozenset({"4", "4/A"})


def cargar_config(ruta: Path) -> dict:
    cfg = json.loads(Path(ruta).read_text(encoding="utf-8"))
    return validar_config(cfg)


def validar_config(cfg: dict) -> dict:
    ua = cfg.get("user_agent")
    if not ua or "@" not in ua:
        raise ValueError("config/sec.json debe traer user_agent con correo de contacto")
    if not ua.isascii():
        raise ValueError("el user_agent debe ser solo ASCII (L-027)")
    return cfg


def _texto(sgml: bytes | str) -> str:
    return sgml.decode("latin-1") if isinstance(sgml, bytes) else sgml


def aceptacion_desde_encabezado(sgml: bytes | str) -> dt.datetime:
    """`<ACCEPTANCE-DATETIME>20261008061239` -> 2026-10-08 06:12:39 America/New_York."""
    m = re.search(r"<ACCEPTANCE-DATETIME>(\d{14})", _texto(sgml))
    if not m:
        raise ValueError("encabezado sin ACCEPTANCE-DATETIME")
    return dt.datetime.strptime(m.group(1), "%Y%m%d%H%M%S").replace(tzinfo=TZ_NY)


def _fecha_compacta(texto: str | None) -> str | None:
    return f"{texto[:4]}-{texto[4:6]}-{texto[6:8]}" if texto and re.fullmatch(r"\d{8}", texto) else None


def _nombre_del_emisor(texto: str, cik: str | int | None) -> str | None:
    """Nombre conforme de la empresa con ese CIK (un filing puede traer varios filers, y el Form 4 al propietario)."""
    objetivo = int(cik) if cik is not None else None
    primero = None
    # hdr.sgml: <CONFORMED-NAME>..\n<CIK>..; .txt: COMPANY CONFORMED NAME: ..\n CENTRAL INDEX KEY: ..
    for m in re.finditer(r"(?:<CONFORMED-NAME>|COMPANY CONFORMED NAME:[ \t]*)([^\r\n]*)[\r\n]+[ \t]*"
                         r"(?:<CIK>|CENTRAL INDEX KEY:[ \t]*)(\d+)", texto):
        nombre = m.group(1).strip()
        if objetivo is not None and int(m.group(2)) == objetivo:
            return nombre
        primero = primero or nombre
    return primero


def leer_encabezado(sgml: bytes | str, cik: str | int | None = None) -> dict:
    """Campos point-in-time del encabezado (`.hdr.sgml` o `.txt`). `aceptacion_oficial` en UTC. Lanza si no hay hora."""
    texto = _texto(sgml)
    fin = texto.find("</SEC-HEADER>")
    cabeza = texto[: fin if fin >= 0 else 20000]
    fecha = re.search(r"(?:<FILING-DATE>|FILED AS OF DATE:\s*)(\d{8})", cabeza)
    forma = re.search(r"(?:^<TYPE>|CONFORMED SUBMISSION TYPE:[ \t]*)([^\r\n]+)", cabeza, re.M)
    return {
        "aceptacion_oficial": aceptacion_desde_encabezado(cabeza).astimezone(dt.timezone.utc),
        "fecha_presentacion_encabezado": _fecha_compacta(fecha.group(1)) if fecha else None,
        "forma_encabezado": forma.group(1).strip() if forma else None,
        "nombre_en_filing": _nombre_del_emisor(cabeza, cik),
    }


def fin_de_dia_et(fecha: str) -> dt.datetime:
    """Tope conservador cuando no hay encabezado: el último segundo de esa fecha en Nueva York, en UTC."""
    d = dt.date.fromisoformat(fecha)
    return dt.datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=TZ_NY).astimezone(dt.timezone.utc)


def cik10(cik: str | int) -> str:
    return str(int(cik)).zfill(10)


def url_submissions(cik: str | int) -> str:
    return f"{URL_SUBMISSIONS}CIK{cik10(cik)}.json"


def url_facts(cik: str | int) -> str:
    return f"{URL_FACTS}CIK{cik10(cik)}.json"


def _carpeta(cik: str | int, accn: str) -> str:
    return f"{URL_ARCHIVOS}{int(cik)}/{accn.replace('-', '')}/"


def url_encabezado(cik: str | int, accn: str) -> str:
    return f"{_carpeta(cik, accn)}{accn}.hdr.sgml"


def url_completo(cik: str | int, accn: str) -> str:
    """Envío completo: encabezado + documentos en UNA petición (para Form 4 evita pedir encabezado y XML por separado)."""
    return f"{_carpeta(cik, accn)}{accn}.txt"


def mapa_tickers(datos: dict) -> dict[str, dict]:
    """`company_tickers_exchange.json` ({"fields": [...], "data": [[cik, name, ticker, exchange], ...]}) -> ticker -> fila."""
    campos = datos["fields"]
    salida: dict[str, dict] = {}
    for fila in datos["data"]:
        d = dict(zip(campos, fila))
        if d.get("ticker"):
            salida.setdefault(str(d["ticker"]).upper(), d)
    return salida


def filas_submissions(bloque: dict) -> list[dict]:
    """Bloque columnar (`filings.recent` o un archivo de `filings.files`) -> filas."""
    filas = []
    for i, accn in enumerate(bloque["accessionNumber"]):
        col = lambda c: (bloque.get(c) or [None] * (i + 1))[i]  # noqa: E731
        filas.append({"accn": accn, "forma": bloque["form"][i], "fecha_presentacion": bloque["filingDate"][i],
                      "fecha_reporte": col("reportDate") or None, "aceptacion_json_crudo": col("acceptanceDateTime"),
                      "documento_primario": col("primaryDocument"), "tamano": col("size"),
                      "items": col("items") or None, "es_xbrl": bool(col("isXBRL"))})
    return filas


def bloque_de_submissions(datos: dict) -> dict:
    """El JSON principal trae `filings.recent`; los archivos adicionales son el bloque columnar directo."""
    return datos["filings"]["recent"] if "filings" in datos else datos


def paginas_adicionales(datos: dict, desde: str | None) -> list[str]:
    """Nombres de `filings.files` que pueden traer filings desde `desde` (lo anterior no hace falta bajarlo)."""
    return [f["name"] for f in datos.get("filings", {}).get("files", [])
            if not desde or str(f.get("filingTo", "9999")) >= desde]
