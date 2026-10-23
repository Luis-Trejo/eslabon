"""Clasifica los 6-K de TSMC: comunicado de ingreso mensual, reporte trimestral con guía, u otro.

Baja lo mínimo: el documento principal; si no trae ni mensual ni guía y es corto (portada), el índice del filing y sus
documentos .htm (anexos). Se saltan por nombre solo los tipos que nunca traen ni mensual ni guía en su nombre moderno
(estados financieros completos `fsx`, `monthend`, dividendos, consejo, asamblea): si eso dejara un hueco, aparecería
como mes o trimestre faltante en el reporte. Para cada 6-K relevante se lee la hora de aceptación del encabezado.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field

from eslabon.experimentos.f01 import parseo
from eslabon.experimentos.f01.edgar import ClienteEdgar, Filing, aceptacion_desde_encabezado

SALTAR_NOMBRE = re.compile(r"fsx|monthend|dividend|boardx|agmx", re.IGNORECASE)
PORTADA_MAX_CHARS = 4000


def texto_html(cuerpo: bytes) -> str:
    import warnings

    from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", XMLParsedAsHTMLWarning)  # algunos anexos de EDGAR son XHTML
        return re.sub(r"\s+", " ", BeautifulSoup(cuerpo, "lxml").get_text(" ", strip=True))


@dataclass
class Clasificado:
    filing: Filing
    tipo: str = "otro"                    # mensual | guia | mensual+guia | otro | saltado
    motivo: str = ""
    documentos: list[str] = field(default_factory=list)
    mensual: parseo.ComunicadoMensual | None = None
    guia: parseo.Guia | None = None
    url_guia: str = ""
    url_mensual: str = ""
    aceptacion_et: dt.datetime | None = None
    errores: list[str] = field(default_factory=list)


def _revisar(c: Clasificado, url: str, texto: str) -> None:
    if c.mensual is None and parseo.es_mensual(texto):
        try:
            c.mensual, c.url_mensual = parseo.parse_mensual(texto), url
        except ValueError as e:
            c.errores.append(f"mensual {url}: {e}")
    if c.guia is None and parseo.tiene_guia(texto):
        try:
            c.guia, c.url_guia = parseo.parse_guia(texto), url
        except ValueError as e:
            c.errores.append(f"guia {url}: {e}")


def clasificar(cliente: ClienteEdgar, f: Filing) -> Clasificado:
    c = Clasificado(f)
    if SALTAR_NOMBRE.search(f.primary_document):
        c.tipo, c.motivo = "saltado", "nombre de documento sin mensual ni guía"
        return c
    texto = texto_html(cliente.bajar(f.url_primario))
    c.documentos.append(f.primary_document)
    _revisar(c, f.url_primario, texto)
    if c.mensual is None and c.guia is None and len(texto) < PORTADA_MAX_CHARS:
        indice = json.loads(cliente.bajar(f.url_indice))
        for it in indice["directory"]["item"]:
            nombre = it["name"]
            if nombre == f.primary_document or not nombre.lower().endswith((".htm", ".html")) or "index" in nombre:
                continue
            url = f.carpeta_url + nombre
            c.documentos.append(nombre)
            _revisar(c, url, texto_html(cliente.bajar(url)))
            if c.mensual or c.guia:
                break
    if c.mensual and c.guia:
        c.tipo = "mensual+guia"
    elif c.mensual:
        c.tipo = "mensual"
    elif c.guia:
        c.tipo = "guia"
    if c.tipo != "otro":
        c.aceptacion_et = aceptacion_desde_encabezado(cliente.bajar(f.url_encabezado))
    return c
