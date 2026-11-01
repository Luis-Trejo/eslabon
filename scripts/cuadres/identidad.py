"""Cuadres de identidad en silver (`identidad_valores`, `sec_filings`) — correr después de OpenFIGI, SEC y silver.

    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I scripts\\cuadres\\identidad.py

Solo SELECT en Athena (CLI de AWS, perfil `default`, workgroup `eslabon`).

1. **Cobertura:** 72 de 72 tickers del universo con FIGI vigente, o el motivo de cada faltante.
2. **COHR (L-024):** hoy es Coherent Corp. (CIK 820318), y sus filings antes de 2022-07 dicen II-VI en el encabezado. El
   Coherent Inc. original (CIK 21510) NO es esta serie.
3. **GOOGL / GOOG:** dos valores distintos (FIGI y ShareClassFIGI distintos) de la misma empresa.
4. **Contra la SEC:** el nombre de OpenFIGI y el de la SEC comparten la primera palabra en las acciones del núcleo; los que
   no, se listan para revisarlos (informativo: "ST SR UTL..." pasa en ETFs, por eso solo acciones).
5. **Cambios de identidad:** tickers con más de una identidad en el tiempo (informativo, primera corrida = 0).

Los valores esperados son de una consulta sin llave a OpenFIGI y de EDGAR el 2026-11-01 (docs/investigacion/21).
Escribe `data/cuadres/identidad-AAAA-MM-DD.json` (no va a git) e imprime un resumen ASCII.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ESPERADO = {
    "COHR": {"figi": "BBG000BLW102", "share_class_figi": "BBG001S5S6N6", "nombre": "COHERENT", "cik": 820318},
    "GOOGL": {"figi": "BBG009S39JX6", "share_class_figi": "BBG009S39JY5", "nombre": "ALPHABET"},
    "GOOG": {"figi": "BBG009S3NB30", "share_class_figi": "BBG009S3NB21", "nombre": "ALPHABET"},
}
COHR_ANTES = "2022-07-01"

SQL_VIGENTE = """
SELECT ticker, figi, composite_figi, share_class_figi, nombre, estado, motivo, tipo, es_control,
       CAST(valid_from AS varchar) AS valid_from
FROM eslabon.identidad_valores WHERE valid_to = DATE '9999-12-31'
"""

SQL_HISTORIA = "SELECT ticker, count(*) AS identidades FROM eslabon.identidad_valores GROUP BY ticker HAVING count(*) > 1"

SQL_COHR = """
SELECT cik, nombre_en_filing, count(*) AS filings, CAST(min(fecha_presentacion) AS varchar) AS desde,
       CAST(max(fecha_presentacion) AS varchar) AS hasta
FROM eslabon.sec_filings
WHERE ticker = 'COHR' AND conocido_desde_fuente = 'encabezado' AND nombre_en_filing IS NOT NULL
GROUP BY cik, nombre_en_filing ORDER BY desde
"""

SQL_NOMBRES_SEC = """
SELECT ticker, max_by(nombre_en_filing, fecha_presentacion) AS nombre FROM eslabon.sec_filings
WHERE nombre_en_filing IS NOT NULL GROUP BY ticker
"""


def _athena():
    spec = importlib.util.spec_from_file_location("cuadre_fred", RAIZ / "scripts" / "cuadres" / "fred.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.athena


def tickers_universo(ruta: Path | None = None) -> list[str]:
    d = json.loads(Path(ruta or RAIZ / "config" / "universo_etapa1.json").read_text(encoding="utf-8"))
    return [x["ticker"] for g in d["grupos"].values() for x in g]


# ------------------------------------------------------------------ lógica pura (con pruebas)
def evaluar_cobertura(vigentes: list[dict], universo: list[str]) -> dict:
    por = {f["ticker"]: f for f in vigentes if f.get("estado") == "mapeado" and f.get("figi")}
    faltan = []
    for t in universo:
        if t not in por:
            motivo = next((f.get("motivo") for f in vigentes if f["ticker"] == t), None) or "sin fila en silver"
            faltan.append({"ticker": t, "motivo": motivo})
    multiples = sorted(t for t, n in Counter(f["ticker"] for f in vigentes if f.get("figi")).items() if n > 1)
    return {"universo": len(universo), "mapeados": len(universo) - len(faltan), "faltantes": faltan,
            "tickers_con_varios_figi": multiples, "pasa": not faltan or all(f["motivo"] != "sin fila en silver" for f in faltan)}


def evaluar_cohr(vigentes: list[dict], filings: list[dict], esperado: dict = ESPERADO["COHR"]) -> dict:
    f = next((x for x in vigentes if x["ticker"] == "COHR"), None)
    problemas = []
    if f is None:
        problemas.append("COHR sin fila vigente")
    else:
        if f.get("figi") != esperado["figi"] or f.get("share_class_figi") != esperado["share_class_figi"]:
            problemas.append(f"FIGI distinto al esperado: {f.get('figi')} / {f.get('share_class_figi')}")
        if esperado["nombre"] not in str(f.get("nombre")).upper():
            problemas.append(f"nombre inesperado: {f.get('nombre')}")
    ciks = {int(x["cik"]) for x in filings}
    if ciks != {esperado["cik"]}:
        problemas.append(f"CIK de COHR en silver: {sorted(ciks)}; se esperaba solo {esperado['cik']} (21510 es Coherent Inc.)")
    antiguos = [x for x in filings if x["desde"] < COHR_ANTES]
    if not antiguos or not all(re.search(r"II[\s-]*VI", str(x["nombre_en_filing"]).upper()) for x in antiguos):
        problemas.append(f"los filings antes de {COHR_ANTES} no dicen II-VI: {[x['nombre_en_filing'] for x in antiguos]}")
    return {"nombres_en_filings": filings, "problemas": problemas, "pasa": not problemas}


def evaluar_clases_google(vigentes: list[dict]) -> dict:
    a = next((x for x in vigentes if x["ticker"] == "GOOGL"), None)
    c = next((x for x in vigentes if x["ticker"] == "GOOG"), None)
    problemas = []
    if not a or not c:
        problemas.append("falta GOOGL o GOOG (GOOG es control, ver conector de OpenFIGI)")
    else:
        for t, x in (("GOOGL", a), ("GOOG", c)):
            e = ESPERADO[t]
            if x.get("figi") != e["figi"] or x.get("share_class_figi") != e["share_class_figi"]:
                problemas.append(f"{t}: FIGI distinto al esperado: {x.get('figi')} / {x.get('share_class_figi')}")
            if e["nombre"] not in str(x.get("nombre")).upper():
                problemas.append(f"{t}: nombre inesperado: {x.get('nombre')}")
        if a.get("figi") == c.get("figi") or a.get("share_class_figi") == c.get("share_class_figi"):
            problemas.append("GOOGL y GOOG comparten FIGI o ShareClassFIGI")
    return {"problemas": problemas, "pasa": not problemas}


def evaluar_nombres(vigentes: list[dict], sec: list[dict]) -> dict:
    primera = lambda n: re.sub(r"[^A-Z0-9]", " ", str(n).upper()).split()[0] if str(n).strip() else ""  # noqa: E731
    nombres = {f["ticker"]: f.get("nombre") for f in vigentes}
    distintos, comparados = [], 0
    for s in sec:
        if s["ticker"] in nombres and nombres[s["ticker"]]:
            comparados += 1
            if primera(nombres[s["ticker"]]) != primera(s["nombre"]):
                distintos.append({"ticker": s["ticker"], "openfigi": nombres[s["ticker"]], "sec": s["nombre"]})
    return {"comparados": comparados, "coinciden": comparados - len(distintos), "distintos": distintos}


def main() -> int:
    athena = _athena()
    vigentes = athena(SQL_VIGENTE)
    c1 = evaluar_cobertura(vigentes, tickers_universo())
    c2 = evaluar_cohr(vigentes, athena(SQL_COHR))
    c3 = evaluar_clases_google(vigentes)
    c4 = evaluar_nombres(vigentes, athena(SQL_NOMBRES_SEC))
    cambios = athena(SQL_HISTORIA)
    reporte = {"ejecutado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "cobertura": c1, "cohr": c2,
               "google": c3, "nombres_vs_sec": c4, "tickers_con_cambios": cambios}
    salida = RAIZ / "data" / "cuadres" / f"identidad-{dt.date.today()}.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(reporte, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Cobertura: {c1['mapeados']} de {c1['universo']} mapeados; faltantes: {c1['faltantes']} -> {'PASA' if c1['pasa'] else 'NO PASA'}")
    print(f"COHR: {c2['problemas'] or 'correcto'} -> {'PASA' if c2['pasa'] else 'NO PASA'}")
    print(f"GOOGL/GOOG: {c3['problemas'] or 'correcto'} -> {'PASA' if c3['pasa'] else 'NO PASA'}")
    print(f"Nombres vs SEC: {c4['coinciden']} de {c4['comparados']} coinciden (informativo). Cambios: {len(cambios)}. Reporte: {salida}")
    return 0 if c1["pasa"] and c2["pasa"] and c3["pasa"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
