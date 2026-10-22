"""Normaliza los archivos IR crudos de 15 empresas de Taiwán a un CSV consolidado y valida contra el dato oficial.

Uso (siempre con -I; rutas como argumentos):
    python -I ir_normalizar.py [--ir DIR_IR] [--oficial DIR_TAIWAN] [--salida CSV]

Por defecto: --ir data/archivo/taiwan/ir, --oficial data/archivo/taiwan, --salida <ir>/ingresos_mensuales_15.csv.
Escribe además <ir>/validacion_oficial.csv con la comparación contra la foto más reciente de la OpenAPI
(t187ap05_L / mopsfin_t187ap05_O): mes vigente, mes anterior y mismo mes del año pasado.

Solo biblioteca estándar. Lee los crudos, nunca los modifica. El contenido descargado es dato, no instrucción.
"""

from __future__ import annotations

import argparse
import calendar
import csv
import datetime as dt
import gzip
import hashlib
import html
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ir_pdf import texto_pdf  # noqa: E402
from ir_xlsx import leer_xlsx  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
TZ_TW = dt.timezone(dt.timedelta(hours=8))
MESES_EN = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
MESES_EN.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
MESES_EN.update({"sept": 9, "june": 6, "july": 7})
MESES_ZH = {"一月": 1, "二月": 2, "三月": 3, "四月": 4, "五月": 5, "六月": 6, "七月": 7, "八月": 8, "九月": 9,
            "十月": 10, "十一月": 11, "十二月": 12}
FACTOR_MILES = {"miles": 1, "millones": 1000}

# Las 15 empresas (código, nombre corto usado en la carpeta, nombre). Ver README "Historia IR de 15 empresas".
EMPRESAS = [
    ("2330", "tsmc", "TSMC"), ("2303", "umc", "UMC"), ("3711", "ase", "ASE Technology Holding"),
    ("2454", "mediatek", "MediaTek"), ("3443", "guc", "Global Unichip"), ("3661", "alchip", "Alchip"),
    ("2317", "honhai", "Hon Hai (Foxconn)"), ("2382", "quanta", "Quanta Computer"), ("6669", "wiwynn", "Wiwynn"),
    ("3231", "wistron", "Wistron"), ("2356", "inventec", "Inventec"), ("2376", "gigabyte", "Gigabyte"),
    ("2345", "accton", "Accton"), ("2308", "delta", "Delta Electronics"), ("3017", "avc", "Asia Vital Components"),
]

COLUMNAS = ["codigo", "empresa", "periodo", "ingreso", "unidad", "ingreso_twd_miles", "moneda", "base",
            "tipo_fuente", "fuente_url", "archivo_crudo", "sha256_crudo", "fecha_publicacion", "origen_fecha_pub",
            "available_at_conservador", "regla_available_at", "nota"]


@dataclass
class Fila:
    codigo: str
    periodo: str  # AAAA-MM
    ingreso: float
    unidad: str  # miles | millones
    archivo: Path
    tipo_fuente: str  # serie_historica (puede traer cifras corregidas) | comunicado_mensual (primera publicación)
    fecha_publicacion: str = ""  # ISO con zona +08:00
    origen_fecha_pub: str = ""
    nota: str = ""
    base: str = "consolidado"
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------- utilidades

def num(txt: str) -> float | None:
    t = html.unescape(str(txt)).replace("\xa0", "").replace(",", "").replace(" ", "").strip()
    if not t or t in ("-", "—"):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def per(anio: int, mes: int) -> str:
    return f"{anio:04d}-{mes:02d}"


def fecha_iso(anio: int, mes: int, dia: int, hora: str = "23:59:59") -> str:
    """Fecha de publicación en hora de Taiwán. Si no se conoce la hora se usa fin de día (conservador)."""
    return f"{anio:04d}-{mes:02d}-{dia:02d}T{hora}+08:00"


def available_conservador(periodo: str) -> tuple[str, str]:
    """Plazo legal: art. 36-I-3 Ley del Mercado de Valores de Taiwán (證券交易法): publicar 'antes del día 10' de cada mes
    el resultado del mes anterior. Si vence en día inhábil se corre al siguiente hábil (art. 48-IV Ley de Procedimiento
    Administrativo, 行政程序法). Sin calendario de feriados: se corre sábado/domingo y el 10 de octubre (fiesta
    nacional); en febrero (Año Nuevo lunar puede ocupar el 10 y extender el plazo hasta ~día 17) se usa el día 20 y en
    junio/septiembre (Barco Dragón / Medio Otoño pueden caer el 10) el día 15, corridos a hábil. Fin de día, +08:00."""
    a, m = map(int, periodo.split("-"))
    a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    dia = {2: 20, 6: 15, 9: 15}.get(m, 10)
    d = dt.date(a, m, dia)
    while d.weekday() >= 5 or (d.month == 10 and d.day == 10):
        d += dt.timedelta(days=1)
    regla = "plazo_legal_dia10_habil" if dia == 10 else f"plazo_legal_holgura_dia{dia}_habil"
    return fecha_iso(d.year, d.month, d.day), regla


_manif_cache: dict[Path, dict[str, dict]] = {}


def manifiesto(carpeta: Path) -> dict[str, dict]:
    if carpeta not in _manif_cache:
        m: dict[str, dict] = {}
        ruta = carpeta / "manifiesto.jsonl"
        if ruta.exists():
            for linea in ruta.read_text(encoding="utf-8").splitlines():
                r = json.loads(linea)
                if r.get("archivo") and r.get("http_status") == 200 and not r.get("error"):
                    m[r["archivo"]] = r  # el último registro gana
        _manif_cache[carpeta] = m
    return _manif_cache[carpeta]


def compactar(txt: str) -> str:
    return re.sub(r"\s+", "", txt)


# ---------------------------------------------------------------- parsers por fuente

def p_tsmc(c: Path) -> list[Fila]:
    ruta = sorted(c.glob("Historical_Monthly_Revenue*.xlsx"))[-1]
    hoja = leer_xlsx(ruta)["Consolidated"]
    cab = next(f for (f, col), v in hoja.items() if v == "Net Revenue")
    meses = {col: MESES_EN[str(v).lower()] for (f, col), v in hoja.items() if f == cab and str(v).lower() in MESES_EN}
    filas = []
    for (f, col), v in hoja.items():
        if col != 1 or not isinstance(v, float) or not 1990 < v < 2100:
            continue
        for mc, mes in meses.items():
            x = hoja.get((f, mc))
            if isinstance(x, float):
                nota = "valor con decimales en la fuente" if x != int(x) else ""
                filas.append(Fila("2330", per(int(v), mes), x, "millones", ruta, "serie_historica", nota=nota))
    return filas


def p_guc(c: Path) -> list[Fila]:
    ruta = sorted(c.glob("*.xlsx"))[-1]
    hoja = next(iter(leer_xlsx(ruta).values()))
    filas = []
    periodos = {}  # fila -> {col: AAAAMM}
    for (f, col), v in hoja.items():
        # fila de periodos: columna A vacía y AAAAMM desde la B (las filas de datos llevan etiqueta en la A)
        if (f, 1) not in hoja and isinstance(v, float) and 199001 <= v <= 210012 and 1 <= int(v) % 100 <= 12:
            periodos.setdefault(f, {})[col] = int(v)
    for (f, col), v in hoja.items():
        if col == 1 and str(v).strip().lower() == "total":
            fp = max(x for x in periodos if x < f)
            for pc, ym in periodos[fp].items():
                x = hoja.get((f, pc))
                if isinstance(x, float):
                    filas.append(Fila("3443", per(ym // 100, ym % 100), x, "miles", ruta, "serie_historica",
                                      nota="fila Total (Turnkey+NRE+Others)"))
    # Fechas de publicación: calendario financiero de la propia página IR (fecha y hora programadas)
    pag = c / "financial__financial-tab_option2.html"
    if pag.exists():
        txt = re.sub(r"<[^>]+>", "\n", pag.read_text(encoding="utf-8", errors="replace"))
        txt = re.sub(r"\s*\n\s*", "\n", html.unescape(txt))
        cal = {}
        for y, mo, d, hh, mes_t, anio_t in re.findall(
                r"(20\d\d)/(\d\d)/(\d\d)\s*\([^)]*\)\s*(\d\d:\d\d)\s*\nMonthly Revenue\s*-\s*([A-Za-z]+)\.?\s+(20\d\d)", txt):
            cal[per(int(anio_t), MESES_EN[mes_t.lower()])] = fecha_iso(int(y), int(mo), int(d), hh + ":00")
        for fl in filas:
            if fl.periodo in cal:
                fl.fecha_publicacion, fl.origen_fecha_pub = cal[fl.periodo], "calendario financiero IR (programada)"
    return filas


def p_wistron(c: Path) -> list[Fila]:
    ruta = c / "Investor_fin_monthly_En.xlsx"
    hoja = next(iter(leer_xlsx(ruta).values()))
    f_cab = next(f for (f, col), v in hoja.items() if isinstance(v, str) and "NT$ Thousand" in v)
    anios = {col: int(v) for (f, col), v in hoja.items() if f == f_cab and isinstance(v, float) and 1990 < v < 2100}
    col_mes = min(anios) - 1
    filas = []
    for (f, col), v in hoja.items():
        if col == col_mes and isinstance(v, str) and v.strip().lower() in MESES_EN:
            mes = MESES_EN[v.strip().lower()]
            for ac, anio in anios.items():
                x = hoja.get((f, ac))
                if isinstance(x, float):
                    nota = "valor con decimales en la fuente" if x != int(x) else ""
                    filas.append(Fila("3231", per(anio, mes), x, "miles", ruta, "serie_historica", nota=nota))
    return filas


def _celdas(fila_html: str) -> list[str]:
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).replace("\xa0", " ").strip()
            for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", fila_html, re.S)]


def p_mediatek(c: Path) -> list[Fila]:
    ruta = c / "financial-information_1.html"
    s = ruta.read_text(encoding="utf-8", errors="replace")
    filas: dict[str, Fila] = {}
    previo = 0
    for m in re.finditer(r"<table.*?</table>", s, re.S):
        ctx = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s[previo:m.start()])))
        previo = m.end()
        anios = re.findall(r"(20\d\d) download Full-year PDF", ctx)
        # 2008-2013 traen dos tablas por año: la consolidada y, después, la no consolidada (se omite).
        if "Unconsolidated" in ctx[-120:] or not anios:
            continue
        anio = int(anios[-1])
        for tr in re.findall(r"<tr.*?</tr>", m.group(0), re.S):
            cel = [x for x in _celdas(tr) if x]
            if len(cel) >= 2 and cel[0].lower().rstrip(".") in MESES_EN:
                v = num(cel[1])
                if v is not None:
                    p = per(anio, MESES_EN[cel[0].lower().rstrip(".")])
                    filas.setdefault(p, Fila("2454", p, v, "millones", ruta, "serie_historica"))
    # Comunicados mensuales en PDF (2021+): fecha de publicación y cifra original
    for pdf in sorted(c.glob("Monthly_Sales_Revenue_*.pdf")):
        t = compactar(texto_pdf(pdf))
        mm = re.search(r"salesfor([A-Za-z]+)(20\d\d)totaledNT\$([\d,]+)million", t)
        fd = re.search(r"Hsinchu,Taiwan,([A-Za-z]+)(\d{1,2}),(20\d\d)", t)
        if not mm:
            continue
        p = per(int(mm.group(2)), MESES_EN[mm.group(1).lower()])
        v = num(mm.group(3))
        fl = filas.get(p)
        if fl is None:
            fl = filas[p] = Fila("2454", p, v, "millones", pdf, "comunicado_mensual")
        elif fl.ingreso != v:
            fl.nota = f"comunicado PDF dice {v:,.0f}; la serie HTML (posible corrección) dice {fl.ingreso:,.0f}"
        if fd:
            fl.fecha_publicacion = fecha_iso(int(fd.group(3)), MESES_EN[fd.group(1).lower()], int(fd.group(2)))
            fl.origen_fecha_pub = f"comunicado PDF ({pdf.name})"
    return list(filas.values())


def _nuxt(s: str) -> list:
    m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', s, re.S)
    return json.loads(m.group(1)) if m else []


def p_honhai(c: Path) -> list[Fila]:
    filas: dict[str, Fila] = {}
    for ruta in sorted(c.glob("reports__category_monthly*.html")):
        a = _nuxt(ruta.read_text(encoding="utf-8", errors="replace"))
        for x in a:
            if not (isinstance(x, dict) and "this_year" in x):
                continue
            my = re.search(r"year_(\d{4})", ruta.name)
            anio = int(my.group(1)) if my else max(a[i] for i in a[x["years"]])
            for m_i in a[a[x["this_year"]]["months"]]:
                d = {k: a[v] for k, v in a[m_i].items()}
                crudo = str(d["amount"])
                v = num(crudo)
                if v is None:
                    continue
                nota = ""
                if not re.fullmatch(r"\d{1,3}(,\d{3})*", crudo.strip()):
                    nota = f"formato anómalo en la fuente ('{crudo}'); se leyó como {v:,.0f}"
                p = per(anio, int(d["month"]))
                fl = Fila("2317", p, v, "millones", ruta, "serie_historica", nota=nota)
                fp = re.search(r"_(20\d\d)(\d\d)(\d\d)_\d+\.pdf$", str(d.get("filePath") or ""))
                if fp:
                    fl.fecha_publicacion = fecha_iso(int(fp.group(1)), int(fp.group(2)), int(fp.group(3)))
                    fl.origen_fecha_pub = "fecha en el nombre del PDF del comunicado (filePath)"
                filas.setdefault(p, fl)
    return list(filas.values())


def p_accton(c: Path) -> list[Fila]:
    # Página en inglés con términos registrados (monthly-merge_1.html); si no, la primera disponible.
    ruta = c / "monthly-merge_1.html" if (c / "monthly-merge_1.html").exists() else c / "monthly-merge.html"
    s = ruta.read_text(encoding="utf-8", errors="replace")
    filas = []
    tabla = re.search(r"<table.*?</table>", s, re.S).group(0)
    cab = None
    for tr in re.findall(r"<tr.*?</tr>", tabla, re.S):
        cel = _celdas(tr)
        if cel and cel[0] == "Month":
            cab = cel
            continue
        if cab and cel and re.fullmatch(r"20\d\d/\d\d", cel[0]):
            v = num(cel[cab.index("Consolidated revenue")])
            if v is not None:
                a, m = cel[0].split("/")
                filas.append(Fila("2345", per(int(a), int(m)), v, "miles", ruta, "serie_historica"))
    return filas


def p_inventec(c: Path) -> list[Fila]:
    ruta = c / "10_1.html"
    s = ruta.read_text(encoding="utf-8", errors="replace")
    d = json.loads(html.unescape(re.search(r'data-page="([^"]+)"', s).group(1)))
    cc = d["props"]["categoryContent"]
    filas = []
    anios: list[int] = []
    for tr in re.findall(r"<tr.*?</tr>", cc, re.S):
        cel = _celdas(tr)
        if cel and "合併營收" in cel[0]:
            if "千元" not in cel[0]:
                raise ValueError(f"Inventec: unidad inesperada {cel[0]!r}")
            anios = [int(re.match(r"(\d+)年", x).group(1)) + 1911 for x in cel[1:]]
        elif cel and cel[0] in MESES_ZH and anios:
            for anio, x in zip(anios, cel[1:]):
                v = num(x)
                if v is not None:
                    filas.append(Fila("2356", per(anio, MESES_ZH[cel[0]]), v, "miles", ruta, "serie_historica"))
    return filas


def p_delta(c: Path) -> list[Fila]:
    filas = []
    for pdf in sorted(c.glob("20????_EN.pdf")):
        anio, mes = int(pdf.name[:4]), int(pdf.name[4:6])
        t = compactar(texto_pdf(pdf))
        fl = None
        m = re.search(r"salesrevenuesfor([A-Za-z]+)(20\d\d)totaledNT\$([\d,]+)million", t, re.I)
        if m:
            if (int(m.group(2)), MESES_EN[m.group(1).lower()]) != (anio, mes):
                raise ValueError(f"Delta {pdf.name}: el texto habla de {m.group(1)} {m.group(2)}")
            fl = Fila("2308", per(anio, mes), num(m.group(3)), "millones", pdf, "comunicado_mensual")
            f = re.search(r"TAIPEI,([A-Za-z]+)(\d{1,2}),(20\d\d)", t)
            if f:
                fl.fecha_publicacion = fecha_iso(int(f.group(3)), MESES_EN[f.group(1).lower()], int(f.group(2)))
        else:
            m = re.search(r"單月合併營收新台幣([\d.,]+)億元", t)
            if m:
                # 億元 = 100 millones de TWD; se guarda en millones (2 decimales de 億 = exacto al millón)
                fl = Fila("2308", per(anio, mes), round(num(m.group(1)) * 100, 2), "millones", pdf,
                          "comunicado_mensual", nota=f"comunicado en chino: {m.group(1)} 億元 convertido a millones")
                f = re.search(r"發佈日期：(\d{2,3})/(\d{1,2})/(\d{1,2})", t)
                if f:
                    fl.fecha_publicacion = fecha_iso(int(f.group(1)) + 1911, int(f.group(2)), int(f.group(3)))
        if fl is None:
            raise ValueError(f"Delta {pdf.name}: no se encontró la cifra")
        if fl.fecha_publicacion:
            fl.origen_fecha_pub = f"comunicado PDF ({pdf.name})"
        filas.append(fl)
    return filas


PARSERS = {"2330": p_tsmc, "3443": p_guc, "3231": p_wistron, "2454": p_mediatek, "2317": p_honhai,
           "2345": p_accton, "2356": p_inventec, "2308": p_delta}


# ---------------------------------------------------------------- oficial y validación

def oficial(dir_tw: Path) -> tuple[dict[tuple[str, str], tuple[float, str]], list[str]]:
    """Última foto de cada fuente oficial. Devuelve {(codigo, periodo): (miles, origen)}."""
    out: dict[tuple[str, str], tuple[float, str]] = {}
    usados = []
    for fuente in ("twse_t187ap05_L", "tpex_t187ap05_O"):
        archivos = sorted((dir_tw / fuente).glob("fecha=*/*.json.gz"))
        if not archivos:
            continue
        ruta = archivos[-1]
        usados.append(str(ruta.relative_to(dir_tw)))
        for r in json.loads(gzip.decompress(ruta.read_bytes())):
            cod, ym = r.get("公司代號"), str(r.get("資料年月", ""))
            if not cod or len(ym) < 4:
                continue
            a, m = int(ym[:-2]) + 1911, int(ym[-2:])
            pa, pm = (a - 1, 12) if m == 1 else (a, m - 1)
            for p, campo in ((per(a, m), "營業收入-當月營收"), (per(pa, pm), "營業收入-上月營收"),
                             (per(a - 1, m), "營業收入-去年當月營收")):
                v = num(r.get(campo, ""))
                if v is not None:
                    out[(cod, p)] = (v, f"{fuente} {campo} ({ruta.parent.name}/{ruta.name})")
    return out, usados


def validar(filas: list[Fila], ofi: dict) -> list[dict]:
    res = []
    for f in filas:
        o = ofi.get((f.codigo, f.periodo))
        if not o:
            continue
        miles_ofi, origen = o
        if f.unidad == "miles":
            ok = abs(f.ingreso - miles_ofi) < 0.5
            dif = f.ingreso - miles_ofi
        else:
            # Precisión de millones: se compara contra el oficial redondeado; se tolera ±1 por truncado vs redondeo
            dif = f.ingreso - miles_ofi / 1000
            ok = abs(dif) <= 1.0
        res.append({"codigo": f.codigo, "periodo": f.periodo, "ir": f.ingreso, "unidad_ir": f.unidad,
                    "oficial_miles": miles_ofi, "diferencia_en_unidad_ir": round(dif, 3),
                    "coincide": "si" if ok else "NO", "origen_oficial": origen})
    return res


# ---------------------------------------------------------------- principal

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ir", type=Path, default=RAIZ / "data" / "archivo" / "taiwan" / "ir")
    ap.add_argument("--oficial", type=Path, default=RAIZ / "data" / "archivo" / "taiwan")
    ap.add_argument("--salida", type=Path)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    salida = a.salida or a.ir / "ingresos_mensuales_15.csv"
    nombres = {c: n for c, _, n in EMPRESAS}
    todas: list[Fila] = []
    resumen = []
    for cod, corto, nombre in EMPRESAS:
        carpeta = a.ir / f"{cod}_{corto}"
        if cod not in PARSERS:
            resumen.append((cod, nombre, "manual por Kike", "", "", 0))
            continue
        filas = sorted(PARSERS[cod](carpeta), key=lambda f: f.periodo)
        per_dup = {f.periodo for f in filas if sum(g.periodo == f.periodo for g in filas) > 1}
        if per_dup:
            raise ValueError(f"{cod}: periodos duplicados {sorted(per_dup)[:5]}")
        todas += filas
        resumen.append((cod, nombre, "IR", filas[0].periodo, filas[-1].periodo, len(filas)))

    sha: dict[Path, str] = {}
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS)
        w.writeheader()
        for f in todas:
            carpeta = f.archivo.parent
            reg = manifiesto(carpeta).get(f.archivo.name, {})
            if f.archivo not in sha:
                sha[f.archivo] = hashlib.sha256(f.archivo.read_bytes()).hexdigest()
            if reg.get("sha256") and reg["sha256"] != sha[f.archivo]:
                raise ValueError(f"sha256 no coincide con el manifiesto: {f.archivo}")
            if f.fecha_publicacion:
                avail, regla = f.fecha_publicacion, "fecha_publicacion"
            else:
                avail, regla = available_conservador(f.periodo)
            valor = int(f.ingreso) if f.ingreso == int(f.ingreso) else f.ingreso
            miles = f.ingreso * FACTOR_MILES[f.unidad]
            w.writerow({
                "codigo": f.codigo, "empresa": nombres[f.codigo], "periodo": f.periodo, "ingreso": valor,
                "unidad": f.unidad, "ingreso_twd_miles": int(round(miles)) if f.unidad == "millones" else valor,
                "moneda": "TWD", "base": f.base, "tipo_fuente": f.tipo_fuente, "fuente_url": reg.get("url", ""),
                "archivo_crudo": str(f.archivo.relative_to(a.ir)).replace("\\", "/"), "sha256_crudo": sha[f.archivo],
                "fecha_publicacion": f.fecha_publicacion, "origen_fecha_pub": f.origen_fecha_pub,
                "available_at_conservador": avail, "regla_available_at": regla, "nota": f.nota,
            })

    ofi, usados = oficial(a.oficial)
    val = validar(todas, ofi)
    with open(a.ir / "validacion_oficial.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(val[0].keys()) if val else ["codigo"])
        w.writeheader()
        w.writerows(val)

    print(f"CSV: {salida} ({len(todas)} filas)")
    print(f"Oficial usado: {', '.join(usados)}")
    print("codigo | empresa | estado | desde | hasta | filas | con fecha_pub | ultimo mes vs oficial")
    for cod, nombre, est, d, h, n in resumen:
        con_fp = sum(1 for f in todas if f.codigo == cod and f.fecha_publicacion)
        v_ult = [v for v in val if v["codigo"] == cod and v["periodo"] == h]
        vt = (f"{v_ult[0]['coincide']} (IR {v_ult[0]['ir']:,.0f} {v_ult[0]['unidad_ir']} vs oficial "
              f"{v_ult[0]['oficial_miles']:,.0f} miles)") if v_ult else "-"
        print(f"{cod} | {nombre} | {est} | {d} | {h} | {n} | {con_fp} | {vt}")
    malas = [v for v in val if v["coincide"] != "si"]
    print(f"Validación: {len(val)} comparaciones, {len(malas)} diferencias")
    for v in malas:
        print("  DIFERENCIA", v)
    return 1 if malas else 0


if __name__ == "__main__":
    raise SystemExit(main())
