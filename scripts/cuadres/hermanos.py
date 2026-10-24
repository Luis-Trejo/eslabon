"""Cuadre "entre hermanos" de los ETFs de referencia: ¿se puede liberar la historia 2000-2015 (Tiingo, fuente única)?

    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I scripts\\cuadres\\hermanos.py            # usa caché si existe
    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I scripts\\cuadres\\hermanos.py --refrescar  # vuelve a consultar Athena

Solo SELECT en Athena (CLI de AWS, perfil `default`, workgroup `eslabon`; helper `athena` de scripts/mesa/paquete_semanal.py).
Caché y reporte en `data/cuadres/` (no van a git).

Idea: antes de 2016 no hay segunda fuente de precios, pero cada ETF tiene "hermanos" (ETFs que se mueven parecido) en la
MISMA fuente. Un cierre malo en un ETF aparece como un rendimiento que sus hermanos no explican y que, al día siguiente,
se "regresa" (ida y vuelta). Un evento real mueve a todos los hermanos.

Método (docs/investigacion/19-cuadre-hermanos.md):
1. Rendimientos logarítmicos diarios corregidos por splits (`acciones_corporativas` de la fuente + splits manuales de
   `config/correcciones_precios.json`) saltando `barras_dudosas` (`eslabon.silver.correcciones.rendimientos_corregidos`).
   Los hermanos se miden sobre el MISMO intervalo (fecha_previa, fecha] del ETF objetivo.
2. Para cada hermano j: regresión r_obj = a + b * r_j en una ventana MÓVIL HACIA ATRÁS de 250 rendimientos (mín. 60),
   escala robusta del residuo (1.4826 * MAD) en esa misma ventana, z_j = residuo de hoy / escala. Sin look-ahead.
   z del día = MEDIANA de los z_j de los hermanos con R^2 >= 0.2 (si ninguno llega, de todos): un hermano con un cierre
   malo no contamina al objetivo. Si el ETF no tiene hermanos fuertes (GLD, UUP), el z degenera en un z-score contra su
   propia volatilidad (lo dice `r2_max`).
   Excepción documentada (`modo = arranque`): los primeros días de cada serie no tienen 60 rendimientos previos; para
   ellos se usa la ventana de los primeros 250 rendimientos de la serie (mira hacia adelante). Es control de calidad
   de datos, no una señal de trading; sin esto, enero de 2000 (el caso QQQ/XLV de L-025) quedaría sin revisar.
3. Se marca |z| > umbral (6 por defecto). "Ida y vuelta": día marcado cuyo día siguiente tiene z de signo contrario,
   |z| >= umbral/2 y un residuo de tamaño parecido (cociente entre 0.5 y 2): típico de UN cierre malo (la barra mala es
   la del primer día). Usa el día siguiente: permitido en control de calidad, nunca en una señal.
4. Clasificación de cada barra sospechosa: CIERRE_MALO_PROBABLE (ida y vuelta, barra plana, cierre fuera de [mínimo,
   máximo], o volumen anómalo + cierre en el extremo y redondo), EVENTO_DE_MERCADO (>= 75 % de los hermanos con su propio
   |z| >= 3 en la misma dirección) o NO_DETERMINADO.
5. Calibración 2016-2026 (donde hay dos fuentes): el detector corre sobre Tiingo y cada marca se compara contra el
   rendimiento de Alpaca en el mismo intervalo (discrepancia real = |r_tiingo - r_alpaca| > 1 %). Además, recall con
   cierres malos plantados (sintéticos) en las series reales de 2016-2026.

Hermanos externos: para bonos y dólar se usan series de FRED ya ingeridas en `macro_diaria` como pseudo-rendimiento
(-cambio diario del rendimiento DGS10/DGS2; cambio log de DTWEXBGS). La regresión estima el signo y la duración sola.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import importlib.util
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ / "src") not in sys.path:  # con -I no hay PYTHONPATH
    sys.path.insert(0, str(RAIZ / "src"))

from eslabon.silver import correcciones as corr  # noqa: E402

VENTANA = 250
MINIMO_OBS = 60
UMBRAL_Z = 6.0
R2_MINIMO = 0.2
UMBRAL_PROPIO = 3.0  # |z| de un hermano contra su propia volatilidad para contar como "se movió"
FRACCION_EVENTO = 0.75
MERCADO_CALMO = 2.0  # mediana de |z propio| de los hermanos por debajo de esto = día normal para ellos
TOL_DISCREPANCIA = 0.01  # |r_tiingo - r_alpaca| > 1 % = discrepancia real entre fuentes
CORTE = "2016-01-01"

# --------------------------------------------------------------------------------------------- grupos de hermanos
# Criterio: mismo mercado/sector o exposición muy parecida, en orden de cercanía. Prefijo "FRED:" = serie de
# macro_diaria (pseudo-rendimiento). Los hermanos sin historia en una fecha simplemente no votan ese día.
GRUPOS: dict[str, list[str]] = {
    # mercado EE.UU.
    "SPY": ["RSP", "DIA", "QQQ", "IWM", "XLI", "XLF", "XLY", "XLK"],
    "QQQ": ["XLK", "SMH", "SOXX", "SPY", "IGV"],
    "IWM": ["RSP", "SPY", "XLI", "XLF", "DIA"],
    "DIA": ["SPY", "RSP", "XLI", "XLF"],
    "RSP": ["SPY", "IWM", "DIA", "XLI"],
    # sectores SPDR: S&P 500 y sectores afines
    "XLK": ["QQQ", "SMH", "SOXX", "IGV", "SPY"],
    "XLF": ["SPY", "RSP", "DIA", "IWM"],
    "XLE": ["SPY", "XLB", "XLI", "COPX"],
    "XLV": ["SPY", "XLP", "XLU", "DIA"],
    "XLI": ["SPY", "DIA", "XLB", "RSP"],
    "XLY": ["SPY", "RSP", "QQQ", "XLI"],
    "XLP": ["SPY", "XLV", "XLU", "DIA"],
    "XLU": ["SPY", "XLP", "XLV", "XLRE"],
    "XLB": ["SPY", "XLI", "XLE", "COPX"],
    "XLRE": ["SPY", "XLU", "RSP", "DTCR"],
    "XLC": ["SPY", "QQQ", "XLK"],
    # semis y software
    "SMH": ["SOXX", "XSD", "XLK", "QQQ"],
    "SOXX": ["SMH", "XSD", "XLK", "QQQ"],
    "XSD": ["SOXX", "SMH", "IWM", "XLK"],
    "IGV": ["XLK", "QQQ", "SPY"],
    # temáticos IA / energía / infraestructura
    "AIQ": ["QQQ", "XLK", "ARTY", "SMH"],
    "ARTY": ["AIQ", "SMH", "QQQ", "XLK"],
    "GRID": ["XLI", "XLU", "SPY"],
    "AIPO": ["XLU", "GRID", "NLR", "URA"],
    "NLR": ["URA", "XLU", "SPY"],
    "URA": ["NLR", "COPX", "XLE"],
    "DTCR": ["XLRE", "XLK", "SPY"],
    "PHO": ["XLU", "XLI", "SPY"],
    "COPX": ["XLB", "XLE", "GLD"],
    # países (cotizan en horario de EE.UU.; comparten el desfase con su mercado local)
    "EWY": ["EWT", "EWJ", "MCHI", "FXI", "SPY"],
    "EWT": ["EWY", "EWJ", "SMH", "MCHI", "FXI"],
    "EWJ": ["EWY", "EWT", "SPY"],
    "FXI": ["MCHI", "EWY", "EWT"],
    "MCHI": ["FXI", "EWT", "EWY"],
    # tasas y crédito
    "TLT": ["IEF", "FRED:DGS10", "LQD"],
    "IEF": ["TLT", "FRED:DGS10", "SHY", "LQD"],
    "SHY": ["IEF", "FRED:DGS2", "TLT"],
    "HYG": ["LQD", "SPY", "IWM"],
    "LQD": ["IEF", "TLT", "FRED:DGS10", "HYG"],
    # oro y dólar (sin hermanos fuertes: el detector degenera en z-score propio)
    "GLD": ["UUP", "TLT", "COPX"],
    "UUP": ["FRED:DTWEXBGS", "GLD", "EWJ"],
}

SQL_BARRAS = """
SELECT fuente, ticker, CAST(fecha AS varchar) AS fecha, apertura, maximo, minimo, cierre, volumen
FROM eslabon.barras_diarias
WHERE fuente IN ('tiingo', 'alpaca') AND anio BETWEEN 1990 AND 2030 AND ticker IN ({tickers})
"""
SQL_SPLITS = """
SELECT fuente, ticker, CAST(fecha_ex AS varchar) AS fecha_ex, factor_split FROM eslabon.acciones_corporativas
WHERE fuente IN ('tiingo', 'alpaca') AND anio BETWEEN 1990 AND 2030 AND tipo IN ('split', 'split_inverso')
  AND ticker IN ({tickers})
"""
SQL_DIVIDENDOS = """
SELECT fuente, ticker, CAST(fecha_ex AS varchar) AS fecha_ex, dividendo FROM eslabon.acciones_corporativas
WHERE fuente IN ('tiingo', 'alpaca') AND anio BETWEEN 1990 AND 2030 AND tipo = 'dividendo' AND dividendo > 0
  AND ticker IN ({tickers})
"""
SQL_MACRO = """
SELECT serie, CAST(fecha AS varchar) AS fecha, max_by(valor, realtime_start) AS valor
FROM eslabon.macro_diaria WHERE serie IN ('DGS10', 'DGS2', 'DTWEXBGS') AND valor IS NOT NULL
GROUP BY serie, fecha
"""


def _athena():
    spec = importlib.util.spec_from_file_location("paquete_semanal", RAIZ / "scripts" / "mesa" / "paquete_semanal.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.athena


# --------------------------------------------------------------------------------------------- series
def series_log(barras: list[dict], splits: dict[str, dict[dt.date, float]], dudosas: set[tuple[str, dt.date]],
               dividendos: dict[str, dict[dt.date, float]] | None = None) -> dict[str, dict[dt.date, float]]:
    """{ticker: {fecha: log-precio acumulado corregido}} (0 en la primera barra buena).

    Rendimiento TOTAL: se suman los dividendos con fecha ex en (fecha_previa, fecha] divididos entre el cierre previo.
    Sin esto, las distribuciones grandes de fin de año (EWT, UUP) y la distribución de XLRE a los tenedores de XLF
    (2016-09-19: Tiingo la registra como dividendo de 4.44) parecen cierres malos."""
    dividendos = dividendos or {}
    por_ticker: dict[str, list] = defaultdict(list)
    for b in barras:
        if b.get("cierre") not in (None, ""):
            por_ticker[b["ticker"]].append((_d(b["fecha"]), float(b["cierre"])))
    salida = {}
    for t, serie in por_ticker.items():
        malas = {f for (tt, f) in dudosas if tt == t}
        rend = corr.rendimientos_corregidos(serie, splits.get(t), malas)
        if not rend:
            continue
        cierres = dict(serie)
        divs = sorted(dividendos.get(t, {}).items())
        f_divs = [f for f, _ in divs]
        acumulado = {rend[0]["fecha_previa"]: 0.0}
        for r in rend:
            p, d = r["fecha_previa"], r["fecha"]
            div = sum(v for _, v in divs[bisect.bisect_right(f_divs, p):bisect.bisect_right(f_divs, d)])
            acumulado[d] = acumulado[p] + math.log(1 + r["rendimiento"] + div / cierres[p])
        salida[t] = acumulado
    return salida


def dividendos_por_ticker(filas: list[dict], fuente: str, correcciones: list[dict] | None = None
                          ) -> dict[str, dict[dt.date, float]]:
    """{ticker: {fecha_ex: monto}} de `acciones_corporativas` tipo dividendo (sin los reclasificados como split)."""
    reclasif = corr.dividendos_reclasificados(correcciones or [])
    salida: dict[str, dict] = defaultdict(dict)
    for f in filas:
        if f["fuente"] != fuente or f.get("dividendo") in (None, ""):
            continue
        fe = _d(f["fecha_ex"])
        if (fuente, f["ticker"], fe) in reclasif:
            continue
        salida[f["ticker"]][fe] = salida[f["ticker"]].get(fe, 0.0) + float(f["dividendo"])
    return dict(salida)


def series_macro(filas: list[dict]) -> dict[str, dict[dt.date, float]]:
    """Pseudo log-precios de FRED: tasas -> -nivel/100 (sube el bono cuando baja la tasa); índices -> log."""
    salida: dict[str, dict] = defaultdict(dict)
    for f in filas:
        v = float(f["valor"])
        clave = f"FRED:{f['serie']}"
        salida[clave][_d(f["fecha"])] = -v / 100 if f["serie"].startswith("DGS") else math.log(v)
    return dict(salida)


def _d(x) -> dt.date:
    return x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x)[:10])


# --------------------------------------------------------------------------------------------- detector
def _ventanas(y: np.ndarray, x: np.ndarray, ventana: int, minimo: int):
    """Para cada t: a, b, escala (MAD) y r2 estimados con los rendimientos [t-ventana, t) válidos.
    Si no hay `minimo` observaciones previas, usa los primeros `ventana` rendimientos de la serie (modo arranque)."""
    n = len(y)
    a = np.full(n, np.nan)
    b = np.full(n, np.nan)
    esc = np.full(n, np.nan)
    r2 = np.full(n, np.nan)
    arranque = np.zeros(n, dtype=bool)
    valido = np.isfinite(y) & np.isfinite(x)
    idx_validos = np.flatnonzero(valido)

    def ajustar(sel):
        yy, xx = y[sel], x[sel]
        vx = xx.var()
        if len(yy) < minimo or vx <= 0:
            return None
        bb = ((xx - xx.mean()) * (yy - yy.mean())).mean() / vx
        aa = yy.mean() - bb * xx.mean()
        e = yy - aa - bb * xx
        s = 1.4826 * np.median(np.abs(e - np.median(e)))
        vy = yy.var()
        rr = 1 - e.var() / vy if vy > 0 else 0.0
        return aa, bb, max(s, 1e-5), rr

    inicial = ajustar(idx_validos[:ventana]) if len(idx_validos) >= minimo else None
    cuenta = np.cumsum(valido)  # validos en [0, t]
    for t in range(n):
        previos = cuenta[t - 1] if t > 0 else 0
        if previos >= minimo:
            fin = previos  # posiciones en idx_validos de [0, previos)
            sel = idx_validos[max(0, fin - ventana):fin]
            res = ajustar(sel)
        else:
            res, arranque[t] = inicial, True
        if res is not None:
            a[t], b[t], esc[t], r2[t] = res
    return a, b, esc, r2, arranque


def _escala_propia(x: np.ndarray, ventana: int, minimo: int) -> np.ndarray:
    """1.4826 * MAD de los `ventana` rendimientos previos (o de los primeros, en arranque)."""
    n = len(x)
    salida = np.full(n, np.nan)
    valido = np.isfinite(x)
    idx = np.flatnonzero(valido)
    cuenta = np.cumsum(valido)
    inicial = None
    if len(idx) >= minimo:
        v = x[idx[:ventana]]
        inicial = 1.4826 * np.median(np.abs(v - np.median(v)))
    for t in range(n):
        previos = cuenta[t - 1] if t > 0 else 0
        if previos >= minimo:
            v = x[idx[max(0, previos - ventana):previos]]
            salida[t] = 1.4826 * np.median(np.abs(v - np.median(v)))
        elif inicial is not None:
            salida[t] = inicial
    return np.maximum(salida, 1e-5)


def detectar(objetivo: str, hermanos: list[str], logp: dict[str, dict[dt.date, float]],
             ventana: int = VENTANA, minimo: int = MINIMO_OBS, desde: str | None = None,
             hasta: str | None = None) -> list[dict]:
    """Una fila por rendimiento del objetivo: z combinado, residuo, z por hermano y z propio de cada hermano."""
    serie = logp.get(objetivo)
    if not serie:
        return []
    fechas = sorted(serie)
    if desde or hasta:  # se recorta la serie (no la ventana): para calibrar solo con datos de un periodo
        fechas = [f for f in fechas if (not desde or str(f) >= desde) and (not hasta or str(f) < hasta)]
    if len(fechas) < 2:
        return []
    pares = list(zip(fechas[:-1], fechas[1:]))
    y = np.array([serie[d] - serie[p] for p, d in pares])
    hs = [h for h in hermanos if h in logp]
    cols = {}
    for h in hs:
        lh = logp[h]
        cols[h] = np.array([(lh[d] - lh[p]) if (p in lh and d in lh) else np.nan for p, d in pares])
    z = np.full((len(pares), len(hs)), np.nan)
    e = np.full((len(pares), len(hs)), np.nan)
    r2 = np.full((len(pares), len(hs)), np.nan)
    zprop = np.full((len(pares), len(hs)), np.nan)
    arr = np.zeros(len(pares), dtype=bool)
    for j, h in enumerate(hs):
        x = cols[h]
        a, b, esc, rr, arranque = _ventanas(y, x, ventana, minimo)
        e[:, j] = y - a - b * x
        z[:, j] = e[:, j] / esc
        r2[:, j] = rr
        zprop[:, j] = x / _escala_propia(x, ventana, minimo)
        arr |= arranque & np.isfinite(z[:, j])
    propia = _escala_propia(y, ventana, minimo)
    salida = []
    for i, (p, d) in enumerate(pares):
        fila = {
            "ticker": objetivo, "fecha": d, "fecha_previa": p, "r": float(y[i]), "z_propio": float(y[i] / propia[i]),
            "arranque": bool(arr[i]),
            "hermanos": {h: {"r": _f(cols[h][i]), "z": _f(z[i, j]), "e": _f(e[i, j]), "r2": _f(r2[i, j]),
                             "z_propio": _f(zprop[i, j])}
                         for j, h in enumerate(hs) if np.isfinite(cols[h][i])},
        }
        salida.append(combinar(fila))
    return salida


def combinar(fila: dict) -> dict:
    """z del día a partir de los hermanos: de los 2 hermanos con mayor R^2 (>= R2_MINIMO) se toma el de MENOR |z|.
    Así un cierre malo del objetivo tiene que contradecir a sus dos mejores hermanos, y un cierre malo de UN hermano no
    basta para marcar al objetivo. Sin hermanos fuertes: z-score contra la volatilidad propia del objetivo."""
    validos = [v for v in fila["hermanos"].values() if v.get("z") is not None and v.get("r2") is not None]
    fuertes = sorted((v for v in validos if v["r2"] >= R2_MINIMO), key=lambda v: -v["r2"])[:2]
    if fuertes:
        mejor = min(fuertes, key=lambda v: abs(v["z"]))
        fila["z"], fila["residuo"] = mejor["z"], mejor["e"]
    else:
        fila["z"], fila["residuo"] = fila["z_propio"], fila["r"]
    fila["r2_max"] = max((v["r2"] for v in validos), default=None)
    fila["n_hermanos"] = len(fuertes)
    return fila


def _f(x) -> float | None:
    return None if x is None or not np.isfinite(x) else round(float(x), 6)


def marcar(filas: list[dict], umbral: float = UMBRAL_Z) -> list[dict]:
    """Días con |z| > umbral; agrega `ida_y_vuelta` y `vuelta_de` (el día marcado es el regreso del anterior)."""
    marcadas = []
    for i, f in enumerate(filas):
        if not abs(f["z"]) > umbral:  # z NaN (sin estimación: < MINIMO_OBS rendimientos en toda la serie) no marca
            continue
        g = dict(f)
        g["ida_y_vuelta"] = _es_ida_y_vuelta(f, filas[i + 1] if i + 1 < len(filas) else None, umbral)
        g["vuelta_de"] = filas[i - 1]["fecha"] if i > 0 and _es_ida_y_vuelta(filas[i - 1], f, umbral) else None
        marcadas.append(g)
    return marcadas


def _es_ida_y_vuelta(hoy: dict, manana: dict | None, umbral: float) -> bool:
    if manana is None or manana["ticker"] != hoy["ticker"] or not abs(hoy["z"]) > umbral or hoy["residuo"] == 0:
        return False
    if not (np.isfinite(manana["z"]) and np.isfinite(manana["residuo"])):
        return False
    cociente = -manana["residuo"] / hoy["residuo"]
    return (math.copysign(1, manana["z"]) != math.copysign(1, hoy["z"]) and abs(manana["z"]) >= umbral / 2
            and 0.5 <= cociente <= 2.0)


# --------------------------------------------------------------------------------------------- clasificación
def _redondo(x: float, fecha: dt.date) -> bool:
    paso = 0.5 if fecha >= dt.date(2001, 4, 9) else 1.0  # antes de la decimalización todo cotizaba en fracciones
    return abs(x / paso - round(x / paso)) < 1e-9


def indicadores_barra(barra: dict | None, mediana_vol: float | None) -> dict:
    if not barra:
        return {}
    o, h, l, c = (float(barra[k]) for k in ("apertura", "maximo", "minimo", "cierre"))
    v = float(barra.get("volumen") or 0)
    fecha = _d(barra["fecha"])
    tol = 1e-6 * max(c, 1)
    ind = {
        # plana CON volumen normal (MRVL 2001-10-02: 1.5 M de acciones a un solo precio); una plana con 35 acciones en
        # un ETF recién listado (XLRE 2015) es un día real casi sin operaciones
        "barra_plana": (abs(o - h) < tol and abs(h - l) < tol and abs(l - c) < tol and v > 0
                        and bool(mediana_vol) and v >= 0.5 * mediana_vol),
        "cierre_fuera_rango": c > h + tol or c < l - tol,
        "volumen_anomalo": bool(mediana_vol) and (v < 0.25 * mediana_vol or v > 8 * mediana_vol),
        "cierre_extremo_redondo": (abs(c - h) < tol or abs(c - l) < tol) and _redondo(c, fecha),
    }
    ind["volumen_relativo"] = round(v / mediana_vol, 3) if mediana_vol else None
    return ind


def es_evento_de_mercado(marca: dict) -> bool:
    """>= 75 % de los hermanos (mín. 2) se movieron fuerte (|z propio| >= 3) en la misma dirección que el objetivo."""
    votos = [hz["z_propio"] for hz in marca["hermanos"].values() if hz.get("z_propio") is not None]
    if len(votos) < 2:
        return False
    mismos = sum(1 for zp in votos if abs(zp) >= UMBRAL_PROPIO and math.copysign(1, zp) == math.copysign(1, marca["r"]))
    return mismos / len(votos) >= FRACCION_EVENTO


def mercado_calmo(marca: dict, limite: float = MERCADO_CALMO) -> bool:
    """Los hermanos no explican el tamaño del movimiento: tuvieron un día normal (mediana de |z propio| < limite) o el
    residuo del objetivo es >= 3 veces la mediana de |rendimiento| de los hermanos (XSD 2010-05-06: -52 % en un día de
    -3.5 % para SOXX/SMH)."""
    zs = [abs(v["z_propio"]) for v in marca["hermanos"].values() if v.get("z_propio") is not None]
    rs = [abs(v["r"]) for v in marca["hermanos"].values() if v.get("r") is not None]
    if zs and float(np.median(zs)) < limite:
        return True
    return bool(rs) and abs(marca["residuo"]) >= 3 * float(np.median(rs))


def clasificar(marca: dict, ind: dict) -> str:
    """Orden: defectos físicos de la barra (plana, cierre fuera de rango) > evento de mercado > ida y vuelta (con
    hermanos en calma) o volumen anómalo con cierre en el extremo y redondo > no determinado. En crisis los rebotes
    reales también "van y vuelven" (calibración 2016-2026: LQD/UUP en 2020-03, SPY 2025-04-09): por eso la ida y vuelta
    solo cuenta como cierre malo si los hermanos tuvieron un día normal."""
    if ind.get("barra_plana") or ind.get("cierre_fuera_rango"):
        return "CIERRE_MALO_PROBABLE"
    if es_evento_de_mercado(marca):
        return "EVENTO_DE_MERCADO"
    if marca.get("ida_y_vuelta") and mercado_calmo(marca):
        return "CIERRE_MALO_PROBABLE"
    if ind.get("volumen_anomalo") and ind.get("cierre_extremo_redondo"):
        return "CIERRE_MALO_PROBABLE"
    return "NO_DETERMINADO"


def medianas_volumen(barras: list[dict], dias: int = 20) -> dict[tuple[str, dt.date], float]:
    """Mediana del volumen de los `dias` previos (sin incluir el día)."""
    por_ticker: dict[str, list] = defaultdict(list)
    for b in barras:
        por_ticker[b["ticker"]].append((_d(b["fecha"]), float(b.get("volumen") or 0)))
    salida = {}
    for t, s in por_ticker.items():
        s.sort()
        vols = [v for _, v in s]
        for i, (f, _) in enumerate(s):
            if i >= 5:
                salida[(t, f)] = float(np.median(vols[max(0, i - dias):i]))
    return salida


def eventos(marcadas: list[dict], barras_idx: dict, medvol: dict) -> list[dict]:
    """Una fila por día marcado, con barra, indicadores y clasificación. El regreso de una ida y vuelta se clasifica
    igual que la ida (la barra sospechosa es la del día anterior)."""
    salida = []
    clase_ida: dict = {}
    for m in marcadas:
        t, f = m["ticker"], m["fecha"]
        barra = barras_idx.get((t, f))
        ind = indicadores_barra(barra, medvol.get((t, f)))
        clase = clasificar(m, ind)
        if m.get("vuelta_de") and clase_ida.get((t, m["vuelta_de"])) == "CIERRE_MALO_PROBABLE":
            clase = "CIERRE_MALO_PROBABLE"
        if m.get("ida_y_vuelta"):
            clase_ida[(t, f)] = clase
        salida.append({
            "ticker": t, "fecha": str(f), "fecha_previa": str(m["fecha_previa"]),
            "r_pct": round(100 * (math.exp(m["r"]) - 1), 3), "z": round(m["z"], 2),
            "residuo_pct": round(100 * m["residuo"], 3), "r2_max": _f(m["r2_max"]), "arranque": m["arranque"],
            "ida_y_vuelta": m["ida_y_vuelta"], "vuelta_de": str(m["vuelta_de"]) if m["vuelta_de"] else None,
            "barra_sospechosa": str(m["vuelta_de"] or f),
            "barra": {k: barra.get(k) for k in ("apertura", "maximo", "minimo", "cierre", "volumen")} if barra else None,
            "indicadores": ind,
            "hermanos": {h: {"r_pct": round(100 * (math.exp(v["r"]) - 1), 3), "z_propio": v["z_propio"]}
                         for h, v in m["hermanos"].items()},
            "clase": clase,
        })
    return salida


# --------------------------------------------------------------------------------------------- calibración
def calibrar(marcadas_t: list[dict], logp_alpaca: dict, todas_t: list[dict], tol: float = TOL_DISCREPANCIA) -> dict:
    """Compara las marcas del detector (sobre Tiingo) con Alpaca en el mismo intervalo.
    Verdad = |r_tiingo - r_alpaca| > tol. Precisión = marcas con discrepancia / marcas comparables.
    Recall = discrepancias (en días comparables) que el detector marcó."""
    def dif(f):
        la = logp_alpaca.get(f["ticker"], {})
        if f["fecha_previa"] in la and f["fecha"] in la:
            ra = la[f["fecha"]] - la[f["fecha_previa"]]
            return abs(math.exp(f["r"]) - math.exp(ra))
        return None

    marcadas_ids = {(m["ticker"], m["fecha"]) for m in marcadas_t}
    comparables = [(f, dif(f)) for f in todas_t]
    comparables = [(f, d) for f, d in comparables if d is not None]
    verdad = {(f["ticker"], f["fecha"]) for f, d in comparables if d > tol}
    m_comp = [m for m in marcadas_t if dif(m) is not None]
    tp = [m for m in m_comp if (m["ticker"], m["fecha"]) in verdad]
    iv = [m for m in m_comp if m.get("ida_y_vuelta") or m.get("vuelta_de")]
    tp_iv = [m for m in iv if (m["ticker"], m["fecha"]) in verdad]
    por_tamano = {}
    for nombre, lo, hi in (("1-2%", 0.01, 0.02), ("2-5%", 0.02, 0.05), (">5%", 0.05, 99)):
        grupo = {(f["ticker"], f["fecha"]) for f, d in comparables if lo < d <= hi}
        por_tamano[nombre] = {"discrepancias": len(grupo), "marcadas": len(grupo & marcadas_ids)}
    return {
        "dias_comparables": len(comparables), "discrepancias_reales": len(verdad),
        "marcas": len(marcadas_t), "marcas_comparables": len(m_comp), "marcas_con_discrepancia": len(tp),
        "precision": round(len(tp) / len(m_comp), 3) if m_comp else None,
        "recall": round(len(verdad & marcadas_ids) / len(verdad), 3) if verdad else None,
        "ida_y_vuelta": len(iv), "ida_y_vuelta_con_discrepancia": len(tp_iv),
        "precision_ida_y_vuelta": round(len(tp_iv) / len(iv), 3) if iv else None,
        "recall_por_tamano": por_tamano,
    }


def resumen_anual(todas: list[dict], evs: list[dict]) -> dict[str, dict[str, dict]]:
    """{ticker: {anio: {dias, z4, z6, r2_mediana, clases...}}}: calidad por año. Un R^2 bajo con sus hermanos indica
    precios rancios o ruidosos (p. ej. los sectores SPDR en 2000 casi no operaban)."""
    acc: dict = defaultdict(lambda: defaultdict(lambda: {"dias": 0, "z4": 0, "z6": 0, "r2": []}))
    for f in todas:
        a = acc[f["ticker"]][str(f["fecha"])[:4]]
        a["dias"] += 1
        if abs(f["z"]) > 4:
            a["z4"] += 1
        if abs(f["z"]) > 6:
            a["z6"] += 1
        if f.get("r2_max") is not None and np.isfinite(f["r2_max"]):
            a["r2"].append(f["r2_max"])
    for e in evs:
        a = acc[e["ticker"]][e["fecha"][:4]]
        a[e["clase"]] = a.get(e["clase"], 0) + 1
    salida: dict = {}
    for t, anios in acc.items():
        salida[t] = {}
        for anio, a in sorted(anios.items()):
            r2 = a.pop("r2")
            a["r2_mediana"] = round(float(np.median(r2)), 3) if r2 else None
            salida[t][anio] = a
    return salida


def plantar(barras: list[dict], n: int, tamano: float, semilla: int, desde: str = CORTE,
            tickers: list[str] | None = None) -> tuple[list[dict], set[tuple[str, dt.date]]]:
    """Copia de `barras` con `n` cierres multiplicados por (1 +/- tamano) en fechas >= desde (separadas >= 5 barras)."""
    rnd = random.Random(semilla)
    por_ticker: dict[str, list[int]] = defaultdict(list)
    for i, b in enumerate(barras):
        if b["fecha"] >= desde and (tickers is None or b["ticker"] in tickers):
            por_ticker[b["ticker"]].append(i)
    candidatos = [(t, idx) for t, lst in por_ticker.items() for idx in lst[60:-2]]
    rnd.shuffle(candidatos)
    elegidos, usados = [], defaultdict(list)
    for t, idx in candidatos:
        if len(elegidos) >= n:
            break
        if all(abs(idx - u) >= 5 for u in usados[t]):
            elegidos.append(idx)
            usados[t].append(idx)
    copia = [dict(b) for b in barras]
    plantados = set()
    for idx in elegidos:
        signo = rnd.choice((-1, 1))
        copia[idx]["cierre"] = float(copia[idx]["cierre"]) * (1 + signo * tamano)
        plantados.add((copia[idx]["ticker"], _d(copia[idx]["fecha"])))
    return copia, plantados


# --------------------------------------------------------------------------------------------- orquestación
def _cache(nombre: str, sql: str, refrescar: bool) -> list[dict]:
    ruta = RAIZ / "data" / "cuadres" / "hermanos_cache" / f"{nombre}.csv"
    if ruta.exists() and not refrescar:
        with open(ruta, encoding="utf-8", newline="") as fh:
            return list(csv.DictReader(fh))
    filas = _athena()(sql)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="") as fh:
        if filas:
            w = csv.DictWriter(fh, fieldnames=list(filas[0]))
            w.writeheader()
            w.writerows(filas)
    return filas


def _splits(filas: list[dict], fuente: str, correcciones: list[dict]) -> dict[str, dict[dt.date, float]]:
    salida: dict[str, dict] = defaultdict(dict)
    for s in filas:
        if s["fuente"] == fuente and s.get("factor_split") not in (None, ""):
            f = _d(s["fecha_ex"])
            salida[s["ticker"]][f] = salida[s["ticker"]].get(f, 1.0) * float(s["factor_split"])
    for (t, f), factor in corr.splits_manuales(correcciones, fuente).items():
        salida[t][f] = salida[t].get(f, 1.0) * factor
    return salida



def preparar(refrescar: bool = False) -> dict:
    """Lee (o baja) los datos y arma splits, dividendos, dudosas y series FRED por fuente."""
    lista = ", ".join(f"'{t}'" for t in GRUPOS)
    barras = _cache("barras", SQL_BARRAS.format(tickers=lista), refrescar)
    splits_filas = _cache("splits", SQL_SPLITS.format(tickers=lista), refrescar)
    div_filas = _cache("dividendos", SQL_DIVIDENDOS.format(tickers=lista), refrescar)
    macro = series_macro(_cache("macro", SQL_MACRO, refrescar))
    correcciones = corr.cargar((RAIZ / "config" / "correcciones_precios.json").read_bytes())
    ctx = {"macro": macro, "correcciones": correcciones, "n_barras": len(barras)}
    for fuente in ("tiingo", "alpaca"):
        ctx[fuente] = {
            "barras": [b for b in barras if b["fuente"] == fuente],
            "splits": _splits(splits_filas, fuente, correcciones),
            "dividendos": dividendos_por_ticker(div_filas, fuente, correcciones),
            "dudosas": corr.barras_dudosas(correcciones, fuente),
        }
    return ctx


def correr(f: dict, macro: dict, desde: str | None, hasta: str | None, umbral: float,
           barras: list[dict] | None = None) -> tuple[list[dict], list[dict], dict]:
    """Corre el detector sobre todos los ETFs de GRUPOS con los datos de una fuente (`f` = ctx[fuente])."""
    logp = series_log(barras if barras is not None else f["barras"], f["splits"], f["dudosas"], f["dividendos"]) | macro
    todas, marcadas = [], []
    for t, hs in GRUPOS.items():
        filas = detectar(t, hs, logp, desde=desde, hasta=hasta)
        todas += filas
        marcadas += marcar(filas, umbral)
    return todas, marcadas, logp


def r_otra_fuente(e: dict, logp_otra: dict) -> float | None:
    la = logp_otra.get(e["ticker"], {})
    f, p = _d(e["fecha"]), _d(e["fecha_previa"])
    return round(100 * (math.exp(la[f] - la[p]) - 1), 3) if f in la and p in la else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refrescar", action="store_true", help="vuelve a consultar Athena (si no, usa el caché)")
    ap.add_argument("--umbral", type=float, default=UMBRAL_Z)
    ap.add_argument("--solo-cache", action="store_true", help="solo baja/lee los datos y termina")
    ap.add_argument("--sin-sinteticos", action="store_true", help="omite la prueba de cierres plantados (más rápido)")
    args = ap.parse_args(argv)
    ctx = preparar(args.refrescar)
    if args.solo_cache:
        print(f"barras {ctx['n_barras']}, series FRED {sorted(ctx['macro'])}")
        return 0
    ti, macro = ctx["tiingo"], ctx["macro"]
    idx_t = {(b["ticker"], _d(b["fecha"])): b for b in ti["barras"]}
    medvol = medianas_volumen(ti["barras"])
    reporte: dict = {"ejecutado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                     "parametros": {"ventana": VENTANA, "minimo_obs": MINIMO_OBS, "umbral_z": args.umbral,
                                    "r2_minimo": R2_MINIMO, "umbral_propio": UMBRAL_PROPIO,
                                    "fraccion_evento": FRACCION_EVENTO, "tol_discrepancia": TOL_DISCREPANCIA},
                     "grupos": GRUPOS, "correcciones_aplicadas": [c["id"] for c in ctx["correcciones"]]}

    # 1) calibración 2016-2026: Tiingo (con hermanos de Tiingo) contra Alpaca
    todas_c, marc_c, _ = correr(ti, macro, CORTE, None, args.umbral)
    al = ctx["alpaca"]
    logp_a = series_log(al["barras"], al["splits"], al["dudosas"], al["dividendos"])
    cal = {f"z>{u:g}": calibrar(marcar(todas_c, u), logp_a, todas_c) for u in (4.0, 5.0, 6.0, 8.0)}
    ev_c = eventos(marc_c, idx_t, medvol)
    cal_clases: dict = defaultdict(lambda: {"marcas": 0, "comparables": 0, "con_discrepancia": 0})
    for e in ev_c:
        e["r_alpaca_pct"] = r_otra_fuente(e, logp_a)
        c = cal_clases[e["clase"]]
        c["marcas"] += 1
        if e["r_alpaca_pct"] is not None:
            c["comparables"] += 1
            c["con_discrepancia"] += abs(e["r_pct"] - e["r_alpaca_pct"]) > 100 * TOL_DISCREPANCIA
    sinteticos = {}
    if not args.sin_sinteticos:  # recall con cierres malos plantados en Tiingo 2016-2026
        for tam in (0.02, 0.05, 0.10, 0.20):
            copia, plantados = plantar(ti["barras"], 300, tam, semilla=int(tam * 1000))
            _, m_s, _ = correr(ti, macro, CORTE, None, args.umbral, barras=copia)
            idx_s = {(b["ticker"], _d(b["fecha"])): b for b in copia}
            ev_s = eventos(m_s, idx_s, medvol)
            clase = {(e["ticker"], _d(e["fecha"])): e["clase"] for e in ev_s}
            hall = plantados & set(clase)
            sinteticos[f"{tam:.0%}"] = {
                "plantados": len(plantados), "detectados": len(hall),
                "recall": round(len(hall) / len(plantados), 3),
                "clasificados_cierre_malo": sum(1 for k in hall if clase[k] == "CIERRE_MALO_PROBABLE"),
                "marcas_totales": len(m_s)}
    # prueba de recuperación: sin las barras dudosas aprobadas (C-002 XSD 2010-05-06), ¿el detector las encuentra?
    logp_sc = series_log(ti["barras"], ti["splits"], set(), ti["dividendos"]) | macro
    recuperacion = []
    for (t, f) in sorted(ti["dudosas"]):
        if t not in GRUPOS:
            continue
        filas = detectar(t, GRUPOS[t], logp_sc, hasta=CORTE if str(f) < CORTE else None)
        ev_r = [e for e in eventos(marcar(filas, args.umbral), idx_t, medvol) if e["barra_sospechosa"] == str(f)]
        recuperacion.append({"ticker": t, "fecha": str(f), "encontrada": bool(ev_r),
                             "clases": sorted({e["clase"] for e in ev_r}), "z": [e["z"] for e in ev_r]})
    reporte["calibracion_2016_2026"] = {"por_umbral": cal, "por_clase": dict(cal_clases),
                                        "sinteticos": sinteticos, "recuperacion_correcciones": recuperacion,
                                        "calidad_por_anio": resumen_anual(todas_c, ev_c), "eventos": ev_c}

    # 2) pre-2016 (Tiingo, fuente única)
    todas_p, marc_p, _ = correr(ti, macro, None, CORTE, args.umbral)
    ev_p = eventos(marc_p, idx_t, medvol)
    conteo: dict = defaultdict(lambda: defaultdict(int))
    for e in ev_p:
        conteo[e["ticker"]][e["clase"]] += 1
    primera: dict = {}
    for b in ti["barras"]:
        if b["ticker"] not in primera or b["fecha"] < primera[b["ticker"]]:
            primera[b["ticker"]] = b["fecha"]
    reporte["pre2016"] = {"eventos": ev_p, "conteo_por_ticker": {t: dict(v) for t, v in sorted(conteo.items())},
                          "calidad_por_anio": resumen_anual(todas_p, ev_p),
                          "primera_fecha_tiingo": dict(sorted(primera.items()))}
    salida = RAIZ / "data" / "cuadres" / f"hermanos-{dt.date.today()}.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(reporte, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    c6 = cal.get(f"z>{args.umbral:g}", cal["z>6"])
    print(f"Calibracion 2016-2026: {c6['marcas']} marcas en {c6['dias_comparables']} dias-ETF; "
          f"{c6['marcas_con_discrepancia']} con discrepancia Alpaca-Tiingo > 1 % (precision {c6['precision']}); "
          f"recall {c6['recall']} de {c6['discrepancias_reales']} discrepancias")
    print(f"  por clase: {dict(cal_clases)}")
    print(f"  recuperacion de barras dudosas aprobadas (sin aplicarlas): {recuperacion}")
    for k, v in sinteticos.items():
        print(f"  plantados {k}: recall {v['recall']} ({v['detectados']}/{v['plantados']}), "
              f"como cierre malo {v['clasificados_cierre_malo']}")
    tot: dict = defaultdict(int)
    for e in ev_p:
        tot[e["clase"]] += 1
    print(f"Pre-2016: {len(ev_p)} dias marcados: {dict(tot)}. Reporte: {salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
