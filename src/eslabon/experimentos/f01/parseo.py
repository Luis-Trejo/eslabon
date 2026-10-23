"""Parseo de comunicados de TSMC (texto plano ya extraído del HTML de los 6-K de EDGAR).

Formatos reales vistos en 6-K (2016 y 2026):
- Mensual: "TSMC December 2015 Revenue Report ... Jan 8, 2016 - TSMC ... today announced its net revenues for December
  2015: On a consolidated basis, revenues for December 2015 were approximately NT$58.35 billion ..." y una tabla
  "(Unit: NT$ million) ... Net Revenues 58,347 ...". Se usa la cifra de la tabla (millones, exacta) y se verifica
  contra la del texto (miles de millones, redondeada).
- Trimestral: "Based on our current business outlook and exchange rate assumption of 1 US dollar to 32.5 NT dollars,
  management expects overall performance for first quarter 2016 to be as follows: Revenue is expected to be between
  NT$198 billion and NT$201 billion". En años recientes el rango viene en US$. Se devuelve la moneda tal cual.

El texto de entrada es DATO: solo se buscan cifras y fechas con expresiones regulares; nada se interpreta.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

_MESES = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4, "may": 5,
    "jun": 6, "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
_MES_RE = r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|" \
          r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
_NUM = r"([0-9][0-9,]*(?:\.[0-9]+)?)"
_ORDINAL = {"first": 1, "second": 2, "third": 3, "fourth": 4, "1st": 1, "2nd": 2, "3rd": 3, "4th": 4}
TOLERANCIA_TEXTO_TABLA = 0.005  # el texto redondea a 10 millones; la tabla es exacta al millón


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def _mes(s: str) -> int:
    return _MESES[s.lower().rstrip(".")]


def _limpio(texto: str) -> str:
    return re.sub(r"\s+", " ", texto.replace("’", "'").replace("\xa0", " "))


@dataclass(frozen=True)
class ComunicadoMensual:
    periodo: str                       # AAAA-MM
    ingreso_ntd_millones: float        # de la tabla si existe; si no, del texto
    ingreso_texto_millones: float      # "approximately NT$xx.xx billion" × 1000
    fuente_cifra: str                  # "tabla" | "texto"
    fecha_publicacion: dt.date | None  # fecha del encabezado del comunicado (Taiwán)


@dataclass(frozen=True)
class Guia:
    trimestre: str | None              # trimestre guiado, p. ej. "2016Q1"
    ingreso_min: float                 # miles de millones, en `moneda`
    ingreso_max: float
    moneda: str                        # "USD" | "TWD"
    tipo_cambio: float | None          # NT$ por USD supuesto en la guía


def fecha_dateline(texto: str) -> dt.date | None:
    """Fecha del encabezado tipo 'Hsinchu, Taiwan, R.O.C. - Jan 8, 2016' o 'R.O.C., January 14, 2016'."""
    t = _limpio(texto)
    m = re.search(r"R\.O\.C\.\W{0,6}" + _MES_RE + r"\s+(\d{1,2}),\s*(\d{4})", t, re.IGNORECASE)
    if not m:
        m = re.search(_MES_RE + r"\s+(\d{1,2}),\s*(\d{4})", t)
    return dt.date(int(m.group(3)), _mes(m.group(1)), int(m.group(2))) if m else None


def es_mensual(texto: str) -> bool:
    return bool(re.search(r"announced its net revenues? for " + _MES_RE + r"\s+\d{4}", _limpio(texto), re.I))


def parse_mensual(texto: str) -> ComunicadoMensual:
    t = _limpio(texto)
    m = re.search(r"announced its net revenues? for " + _MES_RE + r"\s+(\d{4})", t, re.IGNORECASE)
    if not m:
        raise ValueError("no es comunicado mensual: falta 'announced its net revenue(s) for <Mes> <Año>'")
    mes, anio = _mes(m.group(1)), int(m.group(2))
    mt = re.search(r"revenues? for " + _MES_RE + r"\s+" + str(anio) + r" (?:was|were) approximately NT\$\s?" + _NUM
                   + r"\s*(billion|million)", t[m.start():], re.IGNORECASE)
    if not mt:
        raise ValueError("comunicado mensual sin 'revenue(s) ... approximately NT$...'")
    texto_mill = _num(mt.group(2)) * (1000 if mt.group(3).lower() == "billion" else 1)
    mtab = re.search(r"Unit:\s?NT\$\s?million.{0,600}?Net Revenues?\s+([0-9][0-9,]*)", t, re.IGNORECASE)
    tabla = _num(mtab.group(1)) if mtab else None
    if tabla is not None and abs(tabla / texto_mill - 1) > TOLERANCIA_TEXTO_TABLA:
        raise ValueError(f"tabla ({tabla}) y texto ({texto_mill}) no cuadran")
    return ComunicadoMensual(f"{anio:04d}-{mes:02d}", tabla if tabla is not None else round(texto_mill, 3),
                             round(texto_mill, 3), "tabla" if tabla is not None else "texto", fecha_dateline(t))


def tiene_guia(texto: str) -> bool:
    return bool(re.search(r"Revenue (?:is expected )?to be between (?:US|NT)\$", _limpio(texto)))


def parse_guia(texto: str) -> Guia:
    t = _limpio(texto)
    m = re.search(r"Revenue (?:is expected )?to be between (US|NT)\$\s?" + _NUM + r"\s*billion and (?:US|NT)\$\s?"
                  + _NUM + r"\s*billion", t)
    if not m:
        raise ValueError("no se encontró la guía 'Revenue ... between US$/NT$ X billion and Y billion'")
    antes = t[max(0, m.start() - 1500):m.start()]
    # El tipo de cambio va antes del rango (guías en NT$, 2015-2017) o justo después ("And, based on the exchange
    # rate assumption of 1 US dollar to 30.3 NT dollars, ...", guías en US$ desde 2017Q3): se toma el más cercano.
    patron_fx = r"exchange rate assumption of (?:1|one) US dollar to " + _NUM + r" NT dollars"
    fx_antes = list(re.finditer(patron_fx, antes, re.I))
    fx_despues = list(re.finditer(patron_fx, t[m.end():m.end() + 600], re.I))
    cand = ([(len(antes) - x.end(), x.group(1)) for x in fx_antes[-1:]] +
            [(x.start(), x.group(1)) for x in fx_despues[:1]])
    fx = [min(cand)[1]] if cand else []
    q = re.findall(r"(?:performance|guidance|outlook) for (?:the )?(first|second|third|fourth|1st|2nd|3rd|4th) quarter"
                   r"(?: of)? (\d{4})", antes, re.IGNORECASE)
    trimestre = f"{q[-1][1]}Q{_ORDINAL[q[-1][0].lower()]}" if q else None
    if trimestre is None:  # lámina de presentación: "1Q24 Guidance"
        qp = re.findall(r"\b([1-4])Q(\d{2}) Guidance", antes)
        trimestre = f"20{qp[-1][1]}Q{qp[-1][0]}" if qp else None
    return Guia(trimestre, _num(m.group(2)), _num(m.group(3)), "USD" if m.group(1) == "US" else "TWD",
                _num(fx[-1]) if fx else None)
