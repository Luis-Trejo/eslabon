"""Exporta instantáneas JSON para el centro de mando (front) desde Athena: precios REALES al cierre diario.

Escribe en `front/public/datos/` (no va a git: son datos) con la forma exacta de `front/src/datos/tipos.ts`:

- `universo.json`   72 tickers de `config/universo_etapa1.json` (capa, rol, anillo) con último cierre y variaciones
                    1d/1s/1m/3m/12m; metadatos de `docs/universo-ia-v0.csv` cuando existen.
- `velas/<T>.json`  velas diarias OHLCV en USD **ajustadas por splits** (acciones_corporativas tiingo + alpaca +
                    manual, solo con fecha ex <= fecha de corte: nada del futuro), saltando `barras_dudosas`.
                    Fuente principal Alpaca desde 2016-01-04; antes, Tiingo solo donde `config/liberacion_historia.json`
                    lo libera. Por tamaño, últimos `--anios` años (3 por defecto).
- `capas.json`      índices equiponderados por capa (base 100, rebalanceo diario) sobre esas velas.
- `macro.json`      DGS10, DGS2, T10Y2Y, VIXCLS, DTWEXBGS (valor vigente de FRED en `macro_diaria`).
- `meta.json`       fecha de corte, hora de exportación, fuentes, resultado de los cuadres y bytes escaneados.

Cuadres (en `meta.json` y en consola; NORTE "cuadrar siempre"):
1. Cierres crudos Alpaca vs Tiingo en la última sesión: filas, % que coincide a < 0.5 %, diferencia máxima.
2. Tickers con dato en la última sesión (deben ser 72).
3. Ningún precio exportado sale de una barra dudosa (se relee lo escrito).
4. Consistencia: el precio del universo = último cierre de su archivo de velas.
5. Splits: en cada fecha ex dentro de la ventana el rendimiento ajustado queda < 25 % (si no, el ajuste falló).
6. Extremos erróneos (`extremo_erroneo` aprobados en `config/correcciones_precios.json`, p. ej. C-007 NVDA 2024-06-10):
   el cierre es bueno y la barra se usa, pero el máximo/mínimo imposible se toma de la otra fuente si existe y cuadra
   (cierre a < 0.5 % y extremo entre el cuerpo y 15 % más allá); si no, se recorta al cuerpo (max(o,c)/min(o,c)).
   Nunca se inventa un precio. Lo aplicado queda en `meta.json` (`correcciones`) y en la nota de las velas.

Si falla un cuadre crítico (3, 4 o sin filas) NO se publica: queda lo anterior y el intento en
`data/front/ultimo_fallido.json`. Los avisos (1 o 2) sí se publican, marcados en `meta.json` y visibles en el front.

Los datos son de CIERRE DIARIO, no tiempo real. Athena: solo SELECT, perfil `default`, workgroup `eslabon`.

Uso:  .venv\\Scripts\\python.exe scripts\\front\\exportar.py [--anios 3] [--destino front/public/datos]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))
AWS = ["aws", "--profile", "default", "--region", "us-east-1"]
DESTINO = RAIZ / "front" / "public" / "datos"
INICIO_DOS_FUENTES = date(2016, 1, 4)
HORIZONTES = {"1s": 5, "1m": 21, "3m": 63, "12m": 252}
TOLERANCIA_CUADRE = 0.005  # 0.5 % (L-014)
MIN_COINCIDE = 0.95  # por debajo: aviso (L-014 midió 99.7 % en 2016-2026)
SALTO_SPLIT = 0.25
MECHA_MAX = 0.15  # un extremo a más de 15 % del cuerpo no se considera posible (mismo umbral que "mechas extremas")
OTRA_FUENTE = {"alpaca": "tiingo", "tiingo": "alpaca"}
USD_POR_TB = 5.0
MIN_BYTES_CONSULTA = 10 * 1024**2  # Athena cobra mínimo 10 MB por consulta
CDMX = timezone(timedelta(hours=-6))  # sin horario de verano

# ETF de referencia de cada capa (el mismo mapa que los mocks); SRVR no está en el universo de la etapa 1 → DTCR.
ETF_CAPA = {
    "L01_nube": "QQQ", "L02_diseno": "SMH", "L03_memoria": "SMH", "L04_foundry": "SMH", "L05_equipo": "SMH",
    "L06_materiales": "SMH", "L07_redes": "SMH", "L08_servidores": "DTCR", "L09_energia": "XLU",
    "L10_red_electrica": "GRID", "L11_enfriamiento": "DTCR", "L12_agua": "PHO", "L13_reits": "DTCR",
    "L14_software": "IGV", "L14_perdedores": "IGV", "ETF": "SPY",
}
MACRO = {
    "DGS10": ("Tesoro 10 años", "%"), "DGS2": ("Tesoro 2 años", "%"), "T10Y2Y": ("Pendiente 10a-2a", "pp"),
    "VIXCLS": ("VIX", "pts"), "DTWEXBGS": ("Dólar amplio (Fed)", "índice"),
}

Consulta = Callable[[str], list[dict]]


# ---------------------------------------------------------------- Athena (solo SELECT)

class Athena:
    """Ejecuta SELECT con la CLI de AWS (perfil default, workgroup eslabon) y lleva la cuenta de bytes escaneados."""

    def __init__(self):
        self.consultas = 0
        self.bytes = 0
        self.bytes_cobrados = 0

    def _cli(self, *args) -> dict:
        r = subprocess.run(AWS + list(args) + ["--output", "json"], capture_output=True, text=True, check=True)
        return json.loads(r.stdout)

    def __call__(self, sql: str) -> list[dict]:
        if not sql.lstrip().upper().startswith(("SELECT", "WITH")):
            raise ValueError("El exportador solo hace SELECT")
        qid = self._cli("athena", "start-query-execution", "--work-group", "eslabon",
                        "--query-string", sql)["QueryExecutionId"]
        while True:
            q = self._cli("athena", "get-query-execution", "--query-execution-id", qid)["QueryExecution"]
            estado = q["Status"]["State"]
            if estado in ("SUCCEEDED", "FAILED", "CANCELLED"):
                break
            time.sleep(1.5)
        if estado != "SUCCEEDED":
            raise RuntimeError(f"Athena {estado}: {q['Status'].get('StateChangeReason', '')}")
        escaneado = int(q.get("Statistics", {}).get("DataScannedInBytes", 0))
        self.consultas += 1
        self.bytes += escaneado
        self.bytes_cobrados += max(escaneado, MIN_BYTES_CONSULTA)
        texto = subprocess.run(AWS + ["s3", "cp", q["ResultConfiguration"]["OutputLocation"], "-"],
                               capture_output=True, text=True, check=True).stdout
        return list(csv.DictReader(io.StringIO(texto)))

    def resumen(self) -> dict:
        return {"consultas": self.consultas, "bytesEscaneados": self.bytes, "bytesCobrados": self.bytes_cobrados,
                "usdAprox": round(self.bytes_cobrados / 1024**4 * USD_POR_TB, 6)}


# ---------------------------------------------------------------- configuración

def leer_universo(raiz: Path = RAIZ) -> list[dict]:
    cfg = json.loads((raiz / "config" / "universo_etapa1.json").read_text(encoding="utf-8"))
    meta_csv = {}
    ruta_csv = raiz / "docs" / "universo-ia-v0.csv"
    if ruta_csv.exists():
        with open(ruta_csv, encoding="utf-8") as f:
            meta_csv = {r["ticker"]: r for r in csv.DictReader(f)}
    salida = []
    for g in cfg["grupos"]["etf_referencia"]:
        c = meta_csv.get(g["ticker"], {})
        salida.append({"ticker": g["ticker"], "capa": "ETF", "anillo": "contexto", "rol": "control",
                       "nombre": c.get("nombre") or g["rol"], "prioridad": c.get("prioridad") or "-",
                       "sicMx": c.get("sic_mx") or "por verificar", "nota": g["rol"] + (f" · {c['nota']}" if c.get("nota") else "")})
    for g in cfg["grupos"]["nucleo_p0"]:
        c = meta_csv.get(g["ticker"], {})
        nota = c.get("nota") or ""
        if g.get("identidad"):
            nota = f"{nota} · IDENTIDAD: {g['identidad']}" if nota else g["identidad"]
        salida.append({"ticker": g["ticker"], "capa": g["capa"], "anillo": "nucleo", "rol": "operable",
                       "nombre": c.get("nombre") or g["ticker"], "prioridad": "P0",
                       "sicMx": c.get("sic_mx") or "por verificar", "nota": nota})
    return salida


def leer_liberacion(raiz: Path = RAIZ) -> dict[str, date]:
    ruta = raiz / "config" / "liberacion_historia.json"
    if not ruta.exists():
        return {}
    d = json.loads(ruta.read_text(encoding="utf-8"))
    return {t: date.fromisoformat(f) for t, f in d.get("liberado_desde", {}).items()}


def leer_extremos(raiz: Path = RAIZ) -> list[dict]:
    """Correcciones `extremo_erroneo` aprobadas de `config/correcciones_precios.json` (lista vacía si no hay archivo)."""
    ruta = raiz / "config" / "correcciones_precios.json"
    if not ruta.exists():
        return []
    from eslabon.silver import correcciones as corr
    return corr.extremos_erroneos(corr.cargar(ruta.read_bytes()), solo_aprobadas=True)


# ---------------------------------------------------------------- SQL

def _lista(tickers) -> str:
    return ", ".join(f"'{t}'" for t in sorted(tickers) if t.replace(".", "").replace("-", "").isalnum())


def sql_barras(tickers, fuente: str, anio_desde: int, anio_hasta: int | None = None, antes_de: date | None = None) -> str:
    filtro = f" AND anio <= {anio_hasta}" if anio_hasta else ""
    filtro += f" AND fecha < date '{antes_de.isoformat()}'" if antes_de else ""
    return (f"SELECT fuente, ticker, fecha, apertura, maximo, minimo, cierre, volumen FROM eslabon.barras_diarias "
            f"WHERE fuente = '{fuente}' AND anio >= {anio_desde}{filtro} AND ticker IN ({_lista(tickers)})")


def sql_splits(tickers, anio_desde: int) -> str:
    return (f"SELECT fuente, ticker, fecha_ex, factor_split FROM eslabon.acciones_corporativas "
            f"WHERE anio >= {anio_desde} AND factor_split IS NOT NULL AND factor_split <> 1 "
            f"AND ticker IN ({_lista(tickers)})")


SQL_DUDOSAS = "SELECT fuente, ticker, fecha, id_correccion FROM eslabon.barras_dudosas"


def sql_barras_puntuales(fuente: str, pares: list[tuple[str, date]]) -> str:
    """Barras de `fuente` para pares (ticker, fecha) concretos (la otra fuente de un extremo erróneo)."""
    validos = [(t, d) for t, d in sorted(pares) if t.replace(".", "").replace("-", "").isalnum()]
    anios = ", ".join(str(a) for a in sorted({d.year for _, d in validos}))
    cond = " OR ".join(f"(ticker = '{t}' AND fecha = date '{d.isoformat()}')" for t, d in validos)
    return (f"SELECT fuente, ticker, fecha, apertura, maximo, minimo, cierre, volumen FROM eslabon.barras_diarias "
            f"WHERE fuente = '{fuente}' AND anio IN ({anios}) AND ({cond})")


def sql_cierres_dia(fuente: str, dia: date) -> str:
    return (f"SELECT ticker, fecha, cierre FROM eslabon.barras_diarias "
            f"WHERE fuente = '{fuente}' AND anio = {dia.year} AND fecha = date '{dia.isoformat()}'")


def sql_macro(desde: date) -> str:
    series = ", ".join(f"'{s}'" for s in MACRO)
    return (f"SELECT serie, fecha, valor FROM eslabon.macro_diaria WHERE serie IN ({series}) "
            f"AND realtime_end = date '9999-12-31' AND fecha >= date '{desde.isoformat()}' AND valor IS NOT NULL")


# ---------------------------------------------------------------- cálculo

def _f(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def unir_splits(filas: list[dict], corte: date) -> tuple[dict[str, dict[date, float]], dict]:
    """{ticker: {fecha_ex: factor}} con fecha ex <= corte. Une tiingo, alpaca y manual; si discrepan manda manual."""
    por = defaultdict(dict)
    for r in filas:
        f = _f(r["factor_split"])
        if f is None or f <= 0 or f == 1:
            continue
        por[(r["ticker"], date.fromisoformat(r["fecha_ex"]))][r["fuente"]] = f
    splits: dict[str, dict[date, float]] = defaultdict(dict)
    futuros, discrepancias = [], []
    for (t, fx), fuentes in sorted(por.items()):
        if fx > corte:
            futuros.append(f"{t} {fx} x{max(fuentes.values()):g} ({'+'.join(sorted(fuentes))})")
            continue
        valores = set(round(v, 6) for v in fuentes.values())
        if len(valores) > 1:
            discrepancias.append(f"{t} {fx} {fuentes}")
        splits[t][fx] = fuentes.get("manual") or fuentes.get("tiingo") or next(iter(fuentes.values()))
    return dict(splits), {"futurosIgnorados": futuros, "discrepancias": discrepancias,
                          "unidos": sum(len(v) for v in splits.values())}


def corte_mayoria(barras: dict[str, list[dict]], fraccion: float = 0.8) -> date:
    """Última sesión que tiene la mayoría de los tickers (una carga parcial no debe mover el corte)."""
    conteo = defaultdict(int)
    for v in barras.values():
        for fecha in {b["fecha"] for b in v}:
            conteo[fecha] += 1
    n = len(barras)
    return max(d for d, k in conteo.items() if k >= fraccion * n)


def ajustar(barras: list[dict], splits: dict[date, float]) -> list[dict]:
    """Velas ajustadas por splits hacia atrás: precio / Π factores con ex en (fecha, corte]; volumen × Π."""
    fechas_ex = sorted(splits)
    salida = []
    for b in sorted(barras, key=lambda x: x["fecha"]):
        k = math.prod(splits[fx] for fx in fechas_ex if fx > b["fecha"])
        salida.append({"t": b["fecha"].isoformat(), "o": round(b["o"] / k, 4), "h": round(b["h"] / k, 4),
                       "l": round(b["l"] / k, 4), "c": round(b["c"] / k, 4), "v": int(round(b["v"] * k)),
                       "_fuente": b["fuente"]})
    return salida


def corregir_extremo(barra: dict, campo: str, otra: dict | None, fuente_otra: str) -> dict:
    """Corrige en sitio el máximo o el mínimo imposible de una barra cruda (el cierre es bueno).

    Toma el extremo de la otra fuente si su cierre cuadra (< 0.5 %) y el valor es posible (entre el cuerpo y 15 % más
    allá); si no, lo recorta al cuerpo. Devuelve el detalle (valor original, nuevo, método y por qué)."""
    clave = "h" if campo == "maximo" else "l"
    cuerpo = max(barra["o"], barra["c"]) if campo == "maximo" else min(barra["o"], barra["c"])
    info = {"campo": campo, "original": barra[clave]}
    motivo, valor = None, None
    if otra is None:
        motivo = f"sin barra de {fuente_otra} ese día"
    else:
        dif = abs(otra["c"] / barra["c"] - 1)
        valor = otra[clave]
        info["otraFuente"] = {"fuente": fuente_otra, "valor": valor, "cierre": otra["c"],
                              "difCierrePct": round(dif * 100, 4)}
        if dif >= TOLERANCIA_CUADRE:
            motivo = f"el cierre de {fuente_otra} no cuadra ({dif * 100:.3f} %)"
        elif valor is None:
            motivo = f"{fuente_otra} no trae {campo}"
        elif campo == "maximo" and not cuerpo <= valor <= cuerpo * (1 + MECHA_MAX):
            motivo = f"el maximo de {fuente_otra} ({valor}) no es posible para el cuerpo {cuerpo}"
        elif campo == "minimo" and not cuerpo * (1 - MECHA_MAX) <= valor <= cuerpo:
            motivo = f"el minimo de {fuente_otra} ({valor}) no es posible para el cuerpo {cuerpo}"
    if motivo is None:
        barra[clave] = valor
        info.update(metodo="otra_fuente", nuevo=valor)
    else:
        barra[clave] = cuerpo
        info.update(metodo="recorte_al_cuerpo", nuevo=cuerpo, motivo=motivo)
    return info


def variacion(velas: list[dict], n: int) -> float | None:
    if len(velas) <= n:
        return None
    return round((velas[-1]["c"] / velas[-1 - n]["c"] - 1) * 100, 2)


def liquidez_txt(velas: list[dict]) -> str:
    ult = velas[-20:]
    if not ult:
        return "-"
    adv = sum(v["c"] * v["v"] for v in ult) / len(ult) / 1e6
    if adv > 1000:
        return ">1000M"
    if adv >= 200:
        return "200-1000M"
    if adv >= 50:
        return "50-200M"
    if adv >= 10:
        return "10-50M"
    return "<10M"


def indices_capa(velas: dict[str, list[dict]], miembros: dict[str, list[str]], fechas: list[str]) -> list[dict]:
    """Índice equiponderado base 100 por capa: cada día, media de los rendimientos de los miembros con dato."""
    cierres = {t: {v["t"]: v["c"] for v in vs} for t, vs in velas.items()}
    salida = []
    for capa, tickers in sorted(miembros.items()):
        serie, nivel = [], 100.0
        for i, f in enumerate(fechas):
            if i > 0:
                rets = [cierres[t][f] / cierres[t][fechas[i - 1]] - 1 for t in tickers
                        if f in cierres.get(t, {}) and fechas[i - 1] in cierres.get(t, {})]
                if rets:
                    nivel *= 1 + sum(rets) / len(rets)
            serie.append(round(nivel, 4))
        salida.append({"id": capa, "n": len(tickers), "etf": ETF_CAPA.get(capa, "SPY"), "serie": serie})
    return salida


def _meta(origen: str, generado: str, nota: str) -> dict:
    return {"simulado": False, "generado": generado, "origen": origen, "nota": nota}


# ---------------------------------------------------------------- exportación

def construir(consulta: Consulta, hoy: date, anios: int = 3, raiz: Path = RAIZ) -> tuple[dict[str, object], dict]:
    """Consulta Athena y arma {ruta relativa: objeto JSON}. Devuelve también el meta con los cuadres."""
    generado = datetime.now(CDMX).isoformat(timespec="seconds")
    universo = leer_universo(raiz)
    tickers = [u["ticker"] for u in universo]
    liberacion = leer_liberacion(raiz)
    desde = hoy - timedelta(days=int(anios * 365.25) + 7)

    # 1) Barras crudas. Alpaca desde 2016-01-04; Tiingo antes, solo si se pide historia previa y está liberada.
    filas = consulta(sql_barras(tickers, "alpaca", max(desde.year, INICIO_DOS_FUENTES.year)))
    if desde < INICIO_DOS_FUENTES:
        filas += consulta(sql_barras(tickers, "tiingo", desde.year, INICIO_DOS_FUENTES.year, INICIO_DOS_FUENTES))
    extremos = leer_extremos(raiz)
    ids_extremo = {e["id"] for e in extremos}
    dudosas_filas = consulta(SQL_DUDOSAS)
    # Un extremo_erroneo también vive en barras_dudosas (tipo/campo), pero su cierre es bueno: la barra NO se salta.
    dudosas = {(r["fuente"], r["ticker"], date.fromisoformat(r["fecha"])) for r in dudosas_filas
               if r.get("id_correccion") not in ids_extremo and r.get("tipo") != "extremo_erroneo"}

    crudas: dict[str, list[dict]] = defaultdict(list)
    saltadas = []
    for r in filas:
        fecha = date.fromisoformat(r["fecha"])
        if fecha < desde:
            continue
        if r["fuente"] == "alpaca" and fecha < INICIO_DOS_FUENTES:
            continue
        if r["fuente"] == "tiingo" and (fecha >= INICIO_DOS_FUENTES or r["ticker"] not in liberacion
                                        or fecha < liberacion[r["ticker"]]):
            continue
        if (r["fuente"], r["ticker"], fecha) in dudosas:
            saltadas.append(f"{r['ticker']} {fecha} ({r['fuente']})")
            continue
        o, h, l, c, v = (_f(r[k]) for k in ("apertura", "maximo", "minimo", "cierre", "volumen"))
        if c is None or c <= 0:
            continue
        crudas[r["ticker"]].append({"fecha": fecha, "o": o or c, "h": h or c, "l": l or c, "c": c, "v": v or 0,
                                    "fuente": r["fuente"]})
    if not crudas:
        raise RuntimeError("Athena no devolvió barras: no hay nada que exportar")

    # 1b) Extremos erróneos: el extremo imposible se toma de la otra fuente si cuadra; si no, se recorta al cuerpo.
    extremos_aplicados, extremos_no_aplicados, en_ventana = [], [], []
    for e in extremos:
        barra = next((b for b in crudas.get(e["ticker"], []) if b["fecha"] == e["fecha"] and b["fuente"] == e["fuente"]),
                     None)
        if barra is None:
            extremos_no_aplicados.append({"id": e["id"], "ticker": e["ticker"], "fecha": e["fecha"].isoformat(),
                                          "fuente": e["fuente"], "motivo": "la barra no está en la ventana exportada"})
        else:
            en_ventana.append((e, barra))
    otras: dict[tuple[str, str, date], dict] = {}
    for fuente_otra in sorted({OTRA_FUENTE.get(e["fuente"], "tiingo") for e, _ in en_ventana}):
        pares = [(e["ticker"], e["fecha"]) for e, _ in en_ventana if OTRA_FUENTE.get(e["fuente"], "tiingo") == fuente_otra]
        for r in consulta(sql_barras_puntuales(fuente_otra, pares)):
            o, h, l, c = (_f(r[k]) for k in ("apertura", "maximo", "minimo", "cierre"))
            if c and c > 0:
                otras[(fuente_otra, r["ticker"], date.fromisoformat(r["fecha"]))] = {"o": o, "h": h, "l": l, "c": c}
    for e, barra in en_ventana:
        fuente_otra = OTRA_FUENTE.get(e["fuente"], "tiingo")
        info = corregir_extremo(barra, e["campo"], otras.get((fuente_otra, e["ticker"], e["fecha"])), fuente_otra)
        extremos_aplicados.append({"id": e["id"], "ticker": e["ticker"], "fecha": e["fecha"].isoformat(),
                                   "fuente": e["fuente"], **info})

    corte = corte_mayoria(crudas)
    for t in crudas:
        crudas[t] = sorted((b for b in crudas[t] if b["fecha"] <= corte), key=lambda b: b["fecha"])

    # 2) Splits de las tres fuentes, solo con fecha ex <= corte (sin look-ahead).
    splits, info_splits = unir_splits(consulta(sql_splits(tickers, desde.year)), corte)

    velas = {t: ajustar(crudas[t], splits.get(t, {})) for t in tickers if crudas.get(t)}

    # 3) Cuadre de splits: en cada fecha ex dentro de la ventana el rendimiento ajustado debe ser < 25 %.
    splits_ventana, splits_mal = [], []
    for t, sp in splits.items():
        idx = {v["t"]: i for i, v in enumerate(velas.get(t, []))}
        for fx in sorted(sp):
            i = idx.get(fx.isoformat())
            if i is None or i == 0:
                continue
            r = velas[t][i]["c"] / velas[t][i - 1]["c"] - 1
            etiqueta = f"{t} {fx} x{sp[fx]:g}: {r * 100:+.2f}%"
            splits_ventana.append(etiqueta)
            if abs(r) >= SALTO_SPLIT:
                splits_mal.append(etiqueta)
    saltos = [f"{t} {vs[i]['t']}: {(vs[i]['c'] / vs[i - 1]['c'] - 1) * 100:+.1f}%"
              for t, vs in velas.items() for i in range(1, len(vs)) if abs(vs[i]["c"] / vs[i - 1]["c"] - 1) >= SALTO_SPLIT]
    # Mechas imposibles (máximo > 15 % sobre el cuerpo o mínimo 15 % debajo): informativo, el precio no se toca.
    mechas = [f"{t} {v['t']} o={v['o']} h={v['h']} l={v['l']} c={v['c']} ({v['_fuente']})"
              for t, vs in velas.items() for v in vs
              if v["h"] > 1.15 * max(v["o"], v["c"]) or v["l"] < 0.85 * min(v["o"], v["c"])]

    # 4) Cuadre Alpaca vs Tiingo (cierres crudos) en la última sesión.
    tiingo = {r["ticker"]: _f(r["cierre"]) for r in consulta(sql_cierres_dia("tiingo", corte))}
    alpaca = {t: b[-1]["c"] for t, b in crudas.items() if b and b[-1]["fecha"] == corte and b[-1]["fuente"] == "alpaca"}
    difs = sorted(((abs(alpaca[t] / tiingo[t] - 1), t) for t in alpaca if tiingo.get(t)), reverse=True)
    coinciden = sum(1 for d, _ in difs if d < TOLERANCIA_CUADRE)
    cruce = {
        "sesion": corte.isoformat(), "filas": len(difs),
        "coincidenPct": round(100 * coinciden / len(difs), 2) if difs else None,
        "tolerancia": "0.5 %", "difMaxPct": round(difs[0][0] * 100, 4) if difs else None,
        "difMaxTicker": difs[0][1] if difs else None,
        "fueraDeTolerancia": [f"{t} {d * 100:.3f}%" for d, t in difs if d >= TOLERANCIA_CUADRE],
        "sinPar": sorted(set(alpaca) ^ {t for t, c in tiingo.items() if c and t in tickers}),
    }
    cruce["estado"] = "ok" if difs and coinciden / len(difs) >= MIN_COINCIDE and len(difs) == len(tickers) else "aviso"

    con_dato = sorted(t for t in tickers if velas.get(t) and velas[t][-1]["t"] == corte.isoformat())
    faltan = sorted(set(tickers) - set(con_dato))

    # 5) Universo, velas, capas.
    fechas = sorted({v["t"] for vs in velas.values() for v in vs})
    archivos: dict[str, object] = {}
    instrumentos = []
    for u in universo:
        vs = velas.get(u["ticker"], [])
        etf = ETF_CAPA.get(u["capa"], "SPY")
        inst = {
            "ticker": u["ticker"], "nombre": u["nombre"], "capa": u["capa"], "anillo": u["anillo"],
            "prioridad": u["prioridad"], "sicMx": u["sicMx"], "liquidez": liquidez_txt(vs), "nota": u["nota"],
            "precio": vs[-1]["c"] if vs else None, "variacionPct": variacion(vs, 1) if vs else None,
            "rol": u["rol"], "etfReferencia": etf if etf in tickers else "SPY",
            "variaciones": {"1d": variacion(vs, 1), **{h: variacion(vs, n) for h, n in HORIZONTES.items()}} if vs else None,
            "ultimaSesion": vs[-1]["t"] if vs else None,
        }
        instrumentos.append(inst)
        if vs:
            tramos = sorted({v["_fuente"] for v in vs})
            notas_corr = "".join(
                f" Corrección {x['id']}: {x['campo']} del {x['fecha']} ({x['fuente']}) {x['original']} -> {x['nuevo']} "
                f"({'tomado de ' + x['otraFuente']['fuente'] if x['metodo'] == 'otra_fuente' else 'recortado al cuerpo'})."
                for x in extremos_aplicados if x["ticker"] == u["ticker"])
            archivos[f"velas/{u['ticker']}.json"] = {
                "meta": _meta(f"datos/velas/{u['ticker']}.json · silver barras_diarias ({'+'.join(tramos)})", generado,
                              f"Velas diarias al cierre (no tiempo real) en USD, ajustadas por splits con fecha ex <= "
                              f"{corte} (acciones_corporativas tiingo+alpaca+manual); sin barras dudosas. "
                              f"Sin ajuste por dividendos (rendimiento de precio).{notas_corr}"),
                "ticker": u["ticker"], "unidad": "usd",
                "velas": [{k: v[k] for k in ("t", "o", "h", "l", "c", "v")} for v in vs],
            }
    archivos["universo.json"] = {
        "meta": _meta("datos/universo.json · config/universo_etapa1.json + silver barras_diarias", generado,
                      f"72 tickers de la etapa 1 (ETFs de referencia + núcleo P0, con sesgo de selección D-019). "
                      f"Precios REALES al cierre del {corte} (no tiempo real), en USD ajustados por splits."),
        "sesion": corte.isoformat(), "unidadPrecio": "usd", "instrumentos": instrumentos,
    }
    miembros = defaultdict(list)
    for u in universo:
        if u["anillo"] == "nucleo" and u["ticker"] in velas:
            miembros[u["capa"]].append(u["ticker"])
    archivos["capas.json"] = {
        "meta": _meta("datos/capas.json · índices equiponderados sobre datos/velas", generado,
                      "Índices por capa del núcleo P0 (base 100 en la primera sesión de la ventana), equiponderados con "
                      "rebalanceo diario sobre precios reales ajustados por splits; cada día promedia a los miembros "
                      "con dato (SKHY entra cuando empezó a cotizar). Sin ETFs."),
        "fechas": fechas, "capas": indices_capa(velas, miembros, fechas),
    }

    # 6) Macro vigente.
    macro_filas = consulta(sql_macro(corte - timedelta(days=45)))
    por_serie = defaultdict(list)
    for r in macro_filas:
        v = _f(r["valor"])
        if v is not None:
            por_serie[r["serie"]].append((r["fecha"], v))
    series = []
    for s, (nombre, unidad) in MACRO.items():
        obs = sorted(por_serie.get(s, []))
        series.append({"id": s, "nombre": nombre, "unidad": unidad,
                       "valor": obs[-1][1] if obs else None, "fecha": obs[-1][0] if obs else None,
                       "previo": obs[-2][1] if len(obs) > 1 else None, "fechaPrevio": obs[-2][0] if len(obs) > 1 else None})
    archivos["macro.json"] = {
        "meta": _meta("datos/macro.json · silver macro_diaria (FRED, realtime_end vigente)", generado,
                      "Último valor publicado por FRED de cada serie (FRED publica con 1-5 días de rezago)."),
        "series": series,
    }

    # 7) Cuadres de lo que se va a escribir (se releen los objetos finales).
    # Una barra dudosa es de una fuente: se busca cada (fuente, ticker, fecha) dudoso entre las velas escritas.
    usadas = {(v["_fuente"], t, v["t"]) for t, vs in velas.items() for v in vs}
    # Cada extremo corregido se relee en las velas escritas: ya no debe quedar como mecha imposible.
    mecha_sigue = []
    for x in extremos_aplicados:
        vela = next((v for v in archivos.get(f"velas/{x['ticker']}.json", {}).get("velas", []) if v["t"] == x["fecha"]),
                    None)
        if vela is None or vela["h"] > (1 + MECHA_MAX) * max(vela["o"], vela["c"]) or \
                vela["l"] < (1 - MECHA_MAX) * min(vela["o"], vela["c"]):
            mecha_sigue.append(f"{x['id']} {x['ticker']} {x['fecha']}")
    escritas = {(t, v["t"]) for r, obj in archivos.items() if r.startswith("velas/") for t in [obj["ticker"]]
                for v in obj["velas"]}
    exportadas_dudosas = sorted(f"{t} {fd} ({fu})" for fu, t, fd in dudosas
                                if (fu, t, fd.isoformat()) in usadas and (t, fd.isoformat()) in escritas)
    inconsistentes = [i["ticker"] for i in instrumentos
                      if i["precio"] is not None and archivos[f"velas/{i['ticker']}.json"]["velas"][-1]["c"] != i["precio"]]

    criticos = []
    if exportadas_dudosas:
        criticos.append("hay precios exportados que vienen de barras dudosas")
    if inconsistentes:
        criticos.append("el precio del universo no cuadra con el último cierre de sus velas")
    if splits_mal:
        criticos.append("algún split no quedó ajustado (salto >= 25 % en su fecha ex)")
    if mecha_sigue:
        criticos.append("un extremo corregido sigue imposible en las velas escritas")
    avisos = []
    if faltan:
        avisos.append(f"{len(faltan)} tickers sin dato en la última sesión: {', '.join(faltan)}")
    if cruce["estado"] != "ok":
        avisos.append("cruce Alpaca vs Tiingo fuera de lo esperado")
    recortes = [x for x in extremos_aplicados if x["metodo"] != "otra_fuente"]
    if recortes:
        avisos.append(f"{len(recortes)} extremos recortados al cuerpo (sin otra fuente que cuadre): "
                      + ", ".join(f"{x['id']} {x['ticker']} {x['fecha']}" for x in recortes))

    meta = {
        "version": 1,
        "fechaCorte": corte.isoformat(),
        "exportado": generado,
        "tipo": "cierre_diario",
        "nota": f"Precios al cierre del {corte} (no tiempo real). Se actualiza una vez al día tras la ingesta nocturna.",
        "ventana": {"desde": fechas[0], "hasta": fechas[-1], "sesiones": len(fechas), "anios": anios},
        "tickers": {"universo": len(tickers), "conVelas": len(velas)},
        "fuentes": [
            {"tabla": "eslabon.barras_diarias", "fuente": "alpaca", "uso": f"OHLCV desde {INICIO_DOS_FUENTES}"},
            {"tabla": "eslabon.barras_diarias", "fuente": "tiingo",
             "uso": "cuadre de la última sesión" + ("; OHLCV antes de 2016 donde está liberado" if desde < INICIO_DOS_FUENTES else "")},
            {"tabla": "eslabon.acciones_corporativas", "fuente": "tiingo+alpaca+manual", "uso": "splits (fecha ex <= corte)"},
            {"tabla": "eslabon.barras_dudosas", "fuente": "config/correcciones_precios.json",
             "uso": "barras con cierre imposible que se saltan (los extremo_erroneo no se saltan)"},
            {"tabla": "config/correcciones_precios.json", "fuente": "repo",
             "uso": "extremo_erroneo aprobados: maximo/minimo de la otra fuente si cuadra, si no recorte al cuerpo"},
            {"tabla": "eslabon.macro_diaria", "fuente": "FRED", "uso": ", ".join(MACRO)},
            {"tabla": "config/universo_etapa1.json", "fuente": "repo", "uso": "universo, capa y rol"},
        ],
        "cuadres": {
            "estado": "falla" if criticos else ("aviso" if avisos else "ok"),
            "criticos": criticos, "avisos": avisos,
            "cruceFuentes": cruce,
            "tickersUltimaSesion": {"esperados": len(tickers), "conDato": len(con_dato), "faltan": faltan,
                                    "estado": "ok" if not faltan else "aviso"},
            "barrasDudosas": {"enSilver": len(dudosas), "saltadasEnVentana": saltadas,
                              "exportadas": exportadas_dudosas, "estado": "ok" if not exportadas_dudosas else "falla"},
            "consistenciaUniverso": {"comparados": sum(1 for i in instrumentos if i["precio"] is not None),
                                     "inconsistentes": inconsistentes, "estado": "ok" if not inconsistentes else "falla"},
            "splits": {**info_splits, "enVentana": splits_ventana, "malAjustados": splits_mal,
                       "estado": "ok" if not splits_mal else "falla"},
            "extremosCorregidos": {"aplicados": len(extremos_aplicados),
                                   "otraFuente": len(extremos_aplicados) - len(recortes), "recortados": len(recortes),
                                   "siguenImposibles": mecha_sigue,
                                   "estado": "falla" if mecha_sigue else ("aviso" if recortes else "ok")},
            "saltosMayores25Pct": saltos,
            "mechasExtremas": mechas,
        },
        "correcciones": {
            "extremosAplicados": extremos_aplicados,
            "extremosNoAplicados": extremos_no_aplicados,
            "barrasSaltadas": saltadas,
            "nota": "Correcciones de config/correcciones_precios.json aplicadas a las velas exportadas. Nunca se inventa "
                    "un precio: el extremo viene de la otra fuente (si cuadra) o se recorta al cuerpo de la barra.",
        },
        "archivos": sorted(archivos) + ["meta.json"],
    }
    return archivos, meta


def publicar(archivos: dict[str, object], meta: dict, destino: Path) -> None:
    """Escribe en un directorio temporal y mueve archivo por archivo; meta.json al final (el front lo vigila)."""
    tmp = destino.parent / (destino.name + ".nuevo")
    shutil.rmtree(tmp, ignore_errors=True)
    for ruta, obj in archivos.items():
        p = tmp / ruta
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (destino / "velas").mkdir(parents=True, exist_ok=True)
    for ruta in archivos:
        os.replace(tmp / ruta, destino / ruta)
    vigentes = {Path(r).name for r in archivos if r.startswith("velas/")}
    for viejo in (destino / "velas").glob("*.json"):
        if viejo.name not in vigentes:
            viejo.unlink()
    (destino / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)


def reporte(meta: dict) -> str:
    c = meta["cuadres"]
    x = c["cruceFuentes"]
    lineas = [
        f"Corte: {meta['fechaCorte']} (cierre) | exportado {meta['exportado']} | ventana {meta['ventana']['desde']}.."
        f"{meta['ventana']['hasta']} ({meta['ventana']['sesiones']} sesiones)",
        f"Cuadre Alpaca vs Tiingo {x['sesion']}: {x['filas']} filas, {x['coincidenPct']} % < 0.5 %, dif. max "
        f"{x['difMaxPct']} % ({x['difMaxTicker']}) -> {x['estado']}",
        f"Tickers con dato en la ultima sesion: {c['tickersUltimaSesion']['conDato']} de "
        f"{c['tickersUltimaSesion']['esperados']} -> {c['tickersUltimaSesion']['estado']}",
        f"Barras dudosas: {c['barrasDudosas']['enSilver']} en silver, {len(c['barrasDudosas']['saltadasEnVentana'])} "
        f"saltadas en la ventana, {len(c['barrasDudosas']['exportadas'])} exportadas -> {c['barrasDudosas']['estado']}",
        f"Consistencia universo vs velas: {c['consistenciaUniverso']['comparados']} comparados, "
        f"{len(c['consistenciaUniverso']['inconsistentes'])} distintos -> {c['consistenciaUniverso']['estado']}",
        f"Splits: {len(c['splits']['enVentana'])} en la ventana, {len(c['splits']['malAjustados'])} mal ajustados, "
        f"{len(c['splits']['futurosIgnorados'])} futuros ignorados, {len(c['splits']['discrepancias'])} discrepancias "
        f"-> {c['splits']['estado']}",
        f"Extremos corregidos: {c['extremosCorregidos']['aplicados']} ({c['extremosCorregidos']['otraFuente']} de la otra "
        f"fuente, {c['extremosCorregidos']['recortados']} recortados) -> {c['extremosCorregidos']['estado']}",
        f"Saltos >= 25 % en velas ajustadas (informativo): {len(c['saltosMayores25Pct'])}",
        f"Mechas extremas (informativo, h/l a > 15 % del cuerpo): {len(c['mechasExtremas'])} {c['mechasExtremas'][:5]}",
        f"ESTADO: {c['estado'].upper()}" + (f" | criticos: {c['criticos']}" if c["criticos"] else "")
        + (f" | avisos: {c['avisos']}" if c["avisos"] else ""),
    ]
    if "athena" in meta:
        a = meta["athena"]
        lineas.append(f"Athena: {a['consultas']} consultas, {a['bytesEscaneados'] / 1024**2:.1f} MB escaneados, "
                      f"~{a['usdAprox']:.5f} USD (con minimo de 10 MB por consulta)")
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--anios", type=float, default=3.0, help="años de velas en los archivos (3 por defecto)")
    ap.add_argument("--destino", type=Path, default=DESTINO)
    args = ap.parse_args(argv)
    athena = Athena()
    archivos, meta = construir(athena, date.today(), args.anios)
    meta["athena"] = athena.resumen()
    print(reporte(meta))
    if meta["cuadres"]["estado"] == "falla":
        fallido = RAIZ / "data" / "front" / "ultimo_fallido.json"
        fallido.parent.mkdir(parents=True, exist_ok=True)
        fallido.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"NO se publico (cuadre critico). Detalle: {fallido}")
        return 2
    publicar(archivos, meta, args.destino)
    print(f"Publicado en {args.destino} ({len(archivos)} archivos + meta.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
