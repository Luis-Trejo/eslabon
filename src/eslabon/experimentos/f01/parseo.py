"""Parseo de comunicados de TSMC (texto plano ya extraído del HTML/PDF).

- Mensual: "TSMC Reports <Mes> <Año> Revenue" / "...revenue for September 2026 was approximately NT$511.86 billion".
- Trimestral (guía): "Revenue is expected to be between US$32.2 billion and US$33.4 billion" + "exchange rate
  assumption of 1 US dollar to 30.4 NT dollars". Si la guía viene en NT$ (posible en los años viejos; NO verificado),
  se devuelve con `moneda="TWD"` y el armado de eventos decide qué hacer (hoy: excluye con motivo, ver `eventos`).

OJO: los patrones se escribieron con el formato conocido del comunicado de sep-2026 (verificado por el escéptico,
https://pr.tsmc.com/english/news/3343) y deben revalidarse contra páginas reales cuando se puedan bajar.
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


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def _mes(s: str) -> int:
    return _MESES[s.lower().rstrip(".")]


@dataclass(frozen=True)
class ComunicadoMensual:
    periodo: str                     # AAAA-MM
    ingreso_ntd_millones: float
    fecha_publicacion: dt.date | None  # fecha local de Taiwán
    hora_publicacion: dt.time | None   # hora local de Taiwán, si el texto la trae


@dataclass(frozen=True)
class Guia:
    ingreso_min: float               # miles de millones, en `moneda`
    ingreso_max: float
    moneda: str                      # "USD" | "TWD"
    tipo_cambio: float | None        # NT$ por USD supuesto en la guía


def fecha_dateline(texto: str) -> dt.date | None:
    """Fecha del encabezado: 'Oct. 8, 2026', 'October 8, 2026' o '2026/10/08' (la primera que aparezca)."""
    m1 = re.search(_MES_RE + r"\s+(\d{1,2}),\s*(\d{4})", texto)
    m2 = re.search(r"\b(20\d\d)[/.-](\d{1,2})[/.-](\d{1,2})\b", texto)
    cands = []
    if m1:
        cands.append((m1.start(), dt.date(int(m1.group(3)), _mes(m1.group(1)), int(m1.group(2)))))
    if m2:
        cands.append((m2.start(), dt.date(int(m2.group(1)), int(m2.group(2)), int(m2.group(3)))))
    return min(cands)[1] if cands else None


def parse_mensual(texto: str) -> ComunicadoMensual:
    t = re.sub(r"\s+", " ", texto)
    m = re.search(r"revenue for " + _MES_RE + r"\s+(\d{4}) was approximately NT\$\s?" + _NUM + r"\s*(billion|million)",
                  t, re.IGNORECASE)
    if not m:
        raise ValueError("no se encontró 'revenue for <Mes> <Año> was approximately NT$...'")
    mes, anio, monto, unidad = _mes(m.group(1)), int(m.group(2)), _num(m.group(3)), m.group(4).lower()
    millones = monto * 1000 if unidad == "billion" else monto
    hora = None
    mh = re.search(r"(?:Issued|Released|Published)[^0-9]{0,40}(?:20\d\d[/.-]\d{1,2}[/.-]\d{1,2})?\s*(\d{1,2}):(\d{2})",
                   t, re.IGNORECASE)
    if mh:
        hora = dt.time(int(mh.group(1)), int(mh.group(2)))
    return ComunicadoMensual(f"{anio:04d}-{mes:02d}", round(millones, 3), fecha_dateline(t), hora)


def parse_guia(texto: str) -> Guia:
    t = re.sub(r"\s+", " ", texto)
    m = re.search(r"[Rr]evenue (?:is expected )?to be between (US|NT)\$\s?" + _NUM + r"\s*billion and (?:US|NT)\$\s?"
                  + _NUM + r"\s*billion", t)
    if not m:
        raise ValueError("no se encontró la guía 'Revenue ... between US$/NT$ X billion and Y billion'")
    fx = re.search(r"exchange rate assumption of 1 US dollar to " + _NUM + r" NT dollars", t, re.IGNORECASE)
    return Guia(_num(m.group(2)), _num(m.group(3)), "USD" if m.group(1) == "US" else "TWD",
                _num(fx.group(1)) if fx else None)
