"""Cuadres de la historia de precios antes de 2016 (Tiingo, fuente única) — correr DESPUÉS del backfill y de silver.

    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I scripts\\cuadres\\pre2016.py
    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I scripts\\cuadres\\pre2016.py --lista-backfill

Solo SELECT en Athena (CLI de AWS, perfil `default`, workgroup `eslabon`; cada consulta tiene tope de 1 GB).

1. **Empalme 2016:** Tiingo contra Alpaca en enero de 2016 (el único tramo donde lo nuevo toca a la segunda fuente).
   Debe cuadrar como L-014: >= 99 % de los cierres con diferencia < 0.5 %. Si no, algo cambió en la descarga.
2. **Continuidad pre-2016:** rendimientos diarios de Tiingo corregidos por splits (`acciones_corporativas` de Tiingo)
   con |r| > 25 %, listados para **revisión manual** (L-016: un salto no es un error automático; buscar el evento).
   Se marca `posible_split_faltante` si el cociente se parece a un split entero (2:1, 3:1, 1:10...) y no hay split
   registrado, y `hueco_largo` si entre las dos barras hay más de 10 días naturales.
3. **Inventario:** primera fecha de cada ticker en Tiingo (inicio de cotización o inicio de la historia de Tiingo) y
   barras pre-2016 por ticker. Recordatorio (L-010): para acciones individuales esta historia viene de un universo
   armado HOY (sesgo de selección); los ETFs de referencia son la parte sana.

`--lista-backfill` imprime el evento para la Lambda con solo los tickers que ya tienen barra de Tiingo en la primera
semana de 2016 (los que empezaron a cotizar después no tienen nada antes y solo gastarían cuota).

Escribe `data/cuadres/pre2016-AAAA-MM-DD.json` (no va a git) e imprime un resumen ASCII.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ / "src") not in sys.path:  # con -I no hay PYTHONPATH: las correcciones viven en src/eslabon/silver
    sys.path.insert(0, str(RAIZ / "src"))
AWS =["aws", "--profile", "default", "--region", "us-east-1"]
TOLERANCIA_EMPALME = 0.005  # 0.5 %, como L-014
MINIMO_EMPALME = 0.99  # fracción de cierres que debe cuadrar
UMBRAL_SALTO = 0.25
SPLITS_COMUNES = (2, 3, 4, 5, 1.5, 10, 20, 1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 10, 1 / 20, 2 / 3)

SQL_EMPALME = """
SELECT t.ticker, CAST(t.fecha AS varchar) AS fecha, t.cierre AS c_tiingo, a.cierre AS c_alpaca
FROM eslabon.barras_diarias t
JOIN eslabon.barras_diarias a ON a.ticker = t.ticker AND a.fecha = t.fecha
WHERE t.fuente = 'tiingo' AND a.fuente = 'alpaca' AND t.anio = 2016 AND a.anio = 2016
  AND t.fecha BETWEEN DATE '2016-01-01' AND DATE '2016-01-31'
"""

SQL_SALTOS = """
WITH b AS (
  SELECT ticker, fecha, cierre,
         lag(cierre) OVER (PARTITION BY ticker ORDER BY fecha) AS previo,
         lag(fecha) OVER (PARTITION BY ticker ORDER BY fecha) AS fecha_previa
  FROM eslabon.barras_diarias WHERE fuente = 'tiingo' AND anio BETWEEN 1990 AND 2016
),
s AS (
  SELECT ticker, fecha_ex, exp(sum(ln(factor_split))) AS factor
  FROM eslabon.acciones_corporativas
  WHERE fuente = 'tiingo' AND anio BETWEEN 1990 AND 2016 AND tipo IN ('split', 'split_inverso')
  GROUP BY ticker, fecha_ex
)
SELECT b.ticker, CAST(b.fecha AS varchar) AS fecha, CAST(b.fecha_previa AS varchar) AS fecha_previa,
       b.cierre, b.previo, coalesce(s.factor, 1.0) AS factor
FROM b LEFT JOIN s ON s.ticker = b.ticker AND s.fecha_ex = b.fecha
WHERE b.previo IS NOT NULL AND b.previo > 0 AND b.fecha < DATE '2016-02-01'
  AND abs(b.cierre * coalesce(s.factor, 1.0) / b.previo - 1) > {umbral}
ORDER BY b.ticker, b.fecha
"""

SQL_SERIES = """
SELECT ticker, CAST(fecha AS varchar) AS fecha, cierre FROM eslabon.barras_diarias
WHERE fuente = 'tiingo' AND anio BETWEEN 1990 AND 2016 AND fecha < DATE '2016-02-01'
"""

SQL_SPLITS_TIINGO = """
SELECT ticker, CAST(fecha_ex AS varchar) AS fecha_ex, factor_split FROM eslabon.acciones_corporativas
WHERE fuente = 'tiingo' AND anio BETWEEN 1990 AND 2016 AND tipo IN ('split', 'split_inverso')
"""

SQL_INVENTARIO = """
SELECT ticker, CAST(min(fecha) AS varchar) AS primera, count_if(fecha < DATE '2016-01-01') AS barras_pre2016,
       count(*) AS barras
FROM eslabon.barras_diarias WHERE fuente = 'tiingo'
GROUP BY ticker ORDER BY ticker
"""


def athena(sql: str) -> list[dict]:
    def cli(*args) -> dict:
        return json.loads(subprocess.run(AWS + list(args) + ["--output", "json"], capture_output=True, text=True,
                                         check=True).stdout)

    qid = cli("athena", "start-query-execution", "--work-group", "eslabon", "--query-string", sql)["QueryExecutionId"]
    while True:
        estado = cli("athena", "get-query-execution", "--query-execution-id", qid)["QueryExecution"]
        s = estado["Status"]["State"]
        if s in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(2)
    if s != "SUCCEEDED":
        raise RuntimeError(f"Athena {s}: {estado['Status'].get('StateChangeReason', '')}")
    texto = subprocess.run(AWS + ["s3", "cp", estado["ResultConfiguration"]["OutputLocation"], "-"],
                           capture_output=True, text=True, check=True).stdout
    return list(csv.DictReader(io.StringIO(texto)))


# ------------------------------------------------------------------ lógica pura (con pruebas)
def evaluar_empalme(filas: list[dict], tolerancia: float = TOLERANCIA_EMPALME, minimo: float = MINIMO_EMPALME) -> dict:
    difs = []
    por_ticker: dict[str, list[float]] = defaultdict(list)
    for f in filas:
        ct, ca = float(f["c_tiingo"]), float(f["c_alpaca"])
        if ca <= 0:
            continue
        d = abs(ct / ca - 1)
        difs.append(d)
        por_ticker[f["ticker"]].append(d)
    if not difs:
        return {"filas": 0, "pasa": False, "motivo": "sin filas comparables (¿falta el backfill o silver?)"}
    dentro = sum(1 for d in difs if d < tolerancia)
    peores = sorted(((max(v), t, sum(1 for d in v if d >= tolerancia)) for t, v in por_ticker.items()), reverse=True)
    return {
        "filas": len(difs),
        "tickers": len(por_ticker),
        "pct_dentro": round(100 * dentro / len(difs), 3),
        "dif_max_pct": round(100 * max(difs), 4),
        "tolerancia_pct": 100 * tolerancia,
        "pasa": dentro / len(difs) >= minimo,
        "peores": [{"ticker": t, "dif_max_pct": round(100 * m, 4), "dias_fuera": n} for m, t, n in peores[:10] if n],
    }


def _parece_split(cociente: float, rel: float = 0.03) -> float | None:
    for s in SPLITS_COMUNES:
        if abs(cociente / s - 1) < rel:
            return s
    return None


def clasificar_saltos(filas: list[dict]) -> list[dict]:
    salida = []
    for f in filas:
        cierre, previo, factor = float(f["cierre"]), float(f["previo"]), float(f["factor"] or 1.0)
        r = cierre * factor / previo - 1
        marcas = []
        crudo = previo / cierre if cierre > 0 else 0.0  # > 1 si el precio "cae" como en un split directo
        if abs(factor - 1.0) < 1e-12 and cierre > 0 and _parece_split(crudo):
            marcas.append(f"posible_split_faltante({_parece_split(crudo):g}:1)")
        if abs(factor - 1.0) >= 1e-12:
            marcas.append(f"split_registrado({factor:g})")
        if f.get("fecha_previa"):
            dias = (dt.date.fromisoformat(f["fecha"]) - dt.date.fromisoformat(f["fecha_previa"])).days
            if dias > 10:
                marcas.append(f"hueco_largo({dias}d)")
        salida.append({"ticker": f["ticker"], "fecha": f["fecha"], "rendimiento_pct": round(100 * r, 2),
                       "marcas": marcas, "revisar": "buscar evento (8-K, split, deslistado) antes de limpiar (L-016)"})
    return salida


def saltos_corregidos(barras: list[dict], splits: list[dict], correcciones: list[dict],
                      umbral: float = UMBRAL_SALTO, corte: str = "2016-02-01") -> list[dict]:
    """Saltos > umbral DESPUÉS de aplicar `config/correcciones_precios.json` (doc 18).

    `barras`: filas {ticker, fecha, cierre} crudas de Tiingo; `splits`: filas {ticker, fecha_ex, factor_split} de
    `acciones_corporativas` fuente tiingo (solo splits). Se suman los splits manuales y se saltan las barras dudosas
    (el rendimiento se mide contra la última barra buena; `fecha_previa` lo dice)."""
    from eslabon.silver import correcciones as corr

    por_ticker: dict[str, list] = defaultdict(list)
    for b in barras:
        if b["fecha"] < corte and b.get("cierre") not in (None, ""):
            por_ticker[b["ticker"]].append((dt.date.fromisoformat(b["fecha"]), float(b["cierre"])))
    fs: dict[str, dict] = defaultdict(dict)
    for s in splits:
        f = dt.date.fromisoformat(s["fecha_ex"])
        fs[s["ticker"]][f] = fs[s["ticker"]].get(f, 1.0) * float(s["factor_split"])
    manuales = corr.splits_manuales(correcciones, "tiingo")
    for (t, f), factor in manuales.items():
        fs[t][f] = fs[t].get(f, 1.0) * factor
    dudosas = corr.barras_dudosas(correcciones, "tiingo")
    salida = []
    for t, serie in sorted(por_ticker.items()):
        malas = {f for (tt, f) in dudosas if tt == t}
        for r in corr.rendimientos_corregidos(serie, fs.get(t), malas):
            if abs(r["rendimiento"]) > umbral:
                marcas = []
                if (r["fecha"] - r["fecha_previa"]).days > 10:
                    marcas.append(f"hueco_largo({(r['fecha'] - r['fecha_previa']).days}d)")
                if any(r["fecha_previa"] < f <= r["fecha"] for (tt, f) in dudosas if tt == t):
                    marcas.append("salta_barra_dudosa")
                salida.append({"ticker": t, "fecha": str(r["fecha"]), "fecha_previa": str(r["fecha_previa"]),
                               "rendimiento_pct": round(100 * r["rendimiento"], 2), "marcas": marcas})
    return salida


def leer_correcciones() -> list[dict]:
    from eslabon.silver import correcciones as corr

    return corr.cargar((RAIZ / "config" / "correcciones_precios.json").read_bytes())


def lista_backfill(inventario: list[dict], corte: str = "2016-01-08") -> list[str]:
    return sorted(f["ticker"] for f in inventario if f["primera"] <= corte)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lista-backfill", action="store_true", help="imprime el evento del backfill y termina")
    args = ap.parse_args(argv)
    inventario = athena(SQL_INVENTARIO)
    if args.lista_backfill:
        evento = {"modo": "historico", "desde": "2000-01-01", "hasta": "2016-01-29",
                  "simbolos": lista_backfill(inventario)}
        print(json.dumps(evento))
        print(f"# {len(evento['simbolos'])} de {len(inventario)} tickers tienen barra de Tiingo en la 1a semana de 2016")
        return 0
    empalme = evaluar_empalme(athena(SQL_EMPALME))
    saltos = clasificar_saltos(athena(SQL_SALTOS.format(umbral=UMBRAL_SALTO)))
    correcciones = leer_correcciones()
    tras = saltos_corregidos(athena(SQL_SERIES), athena(SQL_SPLITS_TIINGO), correcciones)
    reporte = {
        "ejecutado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "empalme_2016_tiingo_vs_alpaca": empalme,
        "saltos_mayores_25pct_pre2016": {"total": len(saltos), "lista": saltos},
        "saltos_tras_correcciones": {"correcciones": [c["id"] for c in correcciones], "total": len(tras),
                                     "lista": tras,
                                     "clasificacion": "docs/investigacion/18-saltos-pre2016.md"},
        "inventario_tiingo": inventario,
        "advertencias": [
            "Antes de 2016 Tiingo es fuente única: nada de esto está cuadrado contra otra fuente.",
            "L-010: el universo es de HOY; para acciones individuales la historia larga agrava el sesgo de selección.",
        ],
    }
    salida = RAIZ / "data" / "cuadres" / f"pre2016-{dt.date.today()}.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(reporte, indent=1, ensure_ascii=False), encoding="utf-8")
    con_pre = sum(1 for f in inventario if int(f["barras_pre2016"] or 0) > 0)
    print(f"Empalme ene-2016: {empalme.get('filas', 0)} filas, {empalme.get('pct_dentro')} % < 0.5 %, "
          f"dif. max {empalme.get('dif_max_pct')} % -> {'PASA' if empalme['pasa'] else 'NO PASA'}")
    print(f"Saltos > 25 % pre-2016 (para revision manual): {len(saltos)}; "
          f"posibles splits faltantes: {sum(1 for s in saltos if any('faltante' in m for m in s['marcas']))}")
    print(f"Saltos > 25 % tras {len(correcciones)} correcciones (config/correcciones_precios.json): {len(tras)}")
    print(f"Tickers con barras pre-2016: {con_pre} de {len(inventario)}. Reporte: {salida}")
    return 0 if empalme["pasa"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
