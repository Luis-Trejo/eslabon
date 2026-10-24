r"""Cuadre de rangos trimestrales 2000-2005: tabla de precios del 10-K (Item 5, fuente primaria en SEC EDGAR) contra
los precios crudos de Tiingo en silver, multiplicados por los splits posteriores que el 10-K ya refleja.

Segunda fuente para la historia pre-2016 (doc 18): si los extremos trimestrales cuadran al centavo, no falta un split
y no hay un cierre corrupto en el extremo. Las cifras del 10-K se capturaron a mano desde las URLs de `U` (2026-10-23).

    # 1) bajar las barras (solo SELECT, perfil default): SELECT ticker, CAST(fecha AS varchar) fecha, apertura, maximo,
    #    minimo, cierre, volumen FROM eslabon.barras_diarias WHERE fuente='tiingo' AND anio BETWEEN 1990 AND 2016
    #    -> data/pre2016/athena/barras_tiingo.csv
    # 2) C:\Dev\radar-mercados\.venv\Scripts\python.exe -I scripts\cuadres\rangos_10k.py [ruta_csv]

Base del 10-K: 'venta'/'intradia' se compara con maximo/minimo; 'cierre'/'bid' con cierres. Salida:
data/pre2016/cuadre_10k.json (fuera de git).
"""
import collections
import csv
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
D = str(RAIZ / "data")
CSV = sys.argv[1] if len(sys.argv) > 1 else D + r"\pre2016\athena\barras_tiingo.csv"
barras = collections.defaultdict(dict)
for r in csv.DictReader(open(CSV, encoding="utf-8")):
    barras[r["ticker"]][r["fecha"]] = r
U = {
 "AMD": "https://www.sec.gov/Archives/edgar/data/2488/0001012870-03-001181.txt",
 "AMZN": "https://www.sec.gov/Archives/edgar/data/1018724/0001032210-02-000059.txt",
 "EQIX01": "https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt",
 "EQIX03": "https://www.sec.gov/Archives/edgar/data/1101239/0000898430-03-002107.txt",
 "EQIX04": "https://www.sec.gov/Archives/edgar/data/1101239/0001193125-04-035568.txt",
 "MRVL01": "https://www.sec.gov/Archives/edgar/data/1058057/0001095811-01-501564.txt",
 "MRVL02": "https://www.sec.gov/Archives/edgar/data/1058057/0000891618-02-002079.txt",
 "NVDA00": "https://www.sec.gov/Archives/edgar/data/1045810/0001012870-00-001346.txt",
 "NVDA01": "https://www.sec.gov/Archives/edgar/data/1045810/0001012870-01-500492.txt",
 "NVDA03": "https://www.sec.gov/Archives/edgar/data/1045810/0001045969-03-001196.txt",
 "NVDA05": "https://www.sec.gov/Archives/edgar/data/1045810/0001045810-05-000008.txt",
 "PWR02": "https://www.sec.gov/Archives/edgar/data/1050915/0000950129-02-001681.txt",
 "PWR03": "https://www.sec.gov/Archives/edgar/data/1050915/0000950129-03-001726.txt",
 "PWR04": "https://www.sec.gov/Archives/edgar/data/1050915/0000950129-04-001307.txt",
}
# (ticker, fuente, periodo, inicio, fin, alto_10k, bajo_10k, factor, base, saltos_cubiertos)
T = [
 ("AMD", "AMD", "Q3-2002", "2002-07-01", "2002-09-29", 10.88, 5.20, 1, "venta", []),
 ("AMD", "AMD", "Q4-2002", "2002-09-30", "2002-12-29", 9.60, 3.10, 1, "venta", [3, 4]),
 ("AMD", "AMD", "Q3-2001", "2001-07-02", "2001-09-30", 30.20, 7.80, 1, "venta", [2]),
 ("AMZN", "AMZN", "Q1-2001", "2001-01-01", "2001-03-31", 21.88, 10.00, 1, "cierre", [6, 7]),
 ("AMZN", "AMZN", "Q2-2001", "2001-04-01", "2001-06-30", 17.56, 8.37, 1, "cierre", [8]),
 ("AMZN", "AMZN", "Q4-2001", "2001-10-01", "2001-12-31", 12.24, 6.01, 1, "cierre", [9, 10]),
 ("EQIX", "EQIX01", "Q4-2000", "2000-10-01", "2000-12-31", 9.75, 3.50, 1, "bid", [16, 17, 18, 19]),
 ("EQIX", "EQIX01", "Q3-2000", "2000-08-11", "2000-09-30", 16.19, 8.88, 1, "bid", []),
 ("EQIX", "EQIX01", "Q1-2001", "2001-01-01", "2001-03-31", 7.00, 1.25, 1, "bid", []),
 ("EQIX", "EQIX01", "Q2-2001", "2001-04-01", "2001-06-30", 1.73, 0.59, 1, "bid", [20, 21, 22]),
 ("EQIX", "EQIX01", "Q3-2001", "2001-07-01", "2001-09-30", 1.43, 0.38, 1, "bid", [23]),
 ("EQIX", "EQIX01", "Q4-2001", "2001-10-01", "2001-12-31", 3.37, 0.39, 1, "bid", [24, 25, 26]),
 ("EQIX", "EQIX03", "Q3-2002", "2002-07-01", "2002-09-30", 18.56, 6.72, 32, "bid", [27, 28, 29]),
 ("EQIX", "EQIX03", "Q4-2002", "2002-10-01", "2002-12-31", 11.52, 5.70, ("2002-12-31", 32, 1), "bid", []),
 ("EQIX", "EQIX04", "Q1-2003", "2003-01-01", "2003-03-31", 7.70, 2.95, 1, "cierre", [30]),
 ("EQIX", "EQIX04", "Q2-2003", "2003-04-01", "2003-06-30", 10.40, 2.90, 1, "cierre", [31]),
 ("EQIX", "EQIX04", "Q3-2003", "2003-07-01", "2003-09-30", 23.37, 8.03, 1, "cierre", [32]),
 ("MRVL", "MRVL01", "FY01-Q3", "2000-07-31", "2000-10-28", 109.75, 41.63, 1, "intradia", [37]),
 ("MRVL", "MRVL02", "FY02-Q1", "2001-01-28", "2001-04-28", 42.00, 7.94, 1, "intradia", [38]),
 ("MRVL", "MRVL02", "FY02-Q3", "2001-07-29", "2001-10-27", 34.88, 12.51, 1, "intradia", [39, 40]),
 ("NVDA", "NVDA00", "FY01-Q1 (al 9-mar-2000)", "2000-01-31", "2000-03-09", 108.00, 35.00, 1, "venta", [41]),
 ("NVDA", "NVDA01", "FY01-Q1", "2000-01-31", "2000-04-30", 75.00, 17.50, 0.5, "venta", [41, 42, 43]),
 ("NVDA", "NVDA01", "FY01-Q4", "2000-10-30", "2001-01-28", 80.00, 27.50, 1, "venta", [44, 45]),
 ("NVDA", "NVDA03", "FY03-Q2", "2002-04-29", "2002-07-28", 40.65, 14.30, 1, "venta", []),
 ("NVDA", "NVDA03", "FY03-Q3", "2002-07-29", "2002-10-27", 16.98, 7.20, 1, "venta", [46]),
 ("NVDA", "NVDA05", "FY05-Q2", "2004-04-26", "2004-07-25", 24.11, 14.40, 1, "venta", []),
 ("NVDA", "NVDA05", "FY05-Q3", "2004-07-26", "2004-10-31", 15.89, 9.30, 1, "venta", [48]),
 ("PWR", "PWR02", "Q2-2001", "2001-04-01", "2001-06-30", 37.50, 20.13, 1, "venta", [50]),
 ("PWR", "PWR03", "Q2-2002", "2002-04-01", "2002-06-30", 18.90, 9.40, 1, "venta", []),
 ("PWR", "PWR03", "Q3-2002", "2002-07-01", "2002-09-30", 10.19, 1.75, 1, "venta", [51]),
 ("PWR", "PWR04", "Q2-2003", "2003-04-01", "2003-06-30", 8.70, 3.18, 1, "venta", [52]),
 ("PWR", "PWR04", "Q3-2003", "2003-07-01", "2003-09-30", 9.87, 4.48, 1, "venta", [53, 54]),
 ("AMD", "AMD06", "Q4-2004", "2004-09-27", "2004-12-26", 24.95, 12.22, 1, "intradia", []),
 ("AMD", "AMD06", "Q1-2005", "2004-12-27", "2005-03-27", 22.37, 14.63, 1, "intradia", [5]),
 # COHR en silver = II-VI Inc. (CIK 820318): su 10-K reporta cierres ajustados por su split 2:1 (ex 2000-09-21)
 ("COHR", "IIVI00", "FY00-Q3", "2000-01-01", "2000-03-31", 35.75, 9.31, 0.5, "cierre", [13]),
 ("COHR", "IIVI00", "FY00-Q4", "2000-04-01", "2000-06-30", 26.75, 14.94, 0.5, "cierre", [14]),
 ("COHR", "IIVI01", "FY01-Q1", "2000-07-01", "2000-09-30", 28.50, 13.31, ("2000-09-21", 0.5, 1), "cierre", [15]),
]
U["AMD06"] = "https://www.sec.gov/Archives/edgar/data/2488/0001193125-06-040130.txt"
U["IIVI00"] = "https://www.sec.gov/Archives/edgar/data/820318/0000820318-00-000055.txt"
U["IIVI01"] = "https://www.sec.gov/Archives/edgar/data/820318/0000820318-01-500018.txt"
salida = []
for t, fu, per, ini, fin, a10, b10, fac, base, cub in T:
    filas = [(f, b) for f, b in barras[t].items() if ini <= f <= fin]
    fx = (lambda f: fac[1] if f < fac[0] else fac[2]) if isinstance(fac, tuple) else (lambda f: fac)
    if base == "intradia" or base == "venta":
        alto = max(float(b["maximo"]) * fx(f) for f, b in filas)
        bajo = min(float(b["minimo"]) * fx(f) for f, b in filas)
    else:  # cierre o bid: comparamos contra cierres (el bid de cierre es lo mas parecido que tenemos)
        alto = max(float(b["cierre"]) * fx(f) for f, b in filas)
        bajo = min(float(b["cierre"]) * fx(f) for f, b in filas)
    fac = list(fac) if isinstance(fac, tuple) else fac
    da, db = alto / a10 - 1, bajo / b10 - 1
    salida.append({"ticker": t, "periodo": per, "inicio": ini, "fin": fin, "base_10k": base, "factor": fac,
                   "alto_10k": a10, "alto_tiingo": round(alto, 4), "dif_alto_pct": round(100 * da, 2),
                   "bajo_10k": b10, "bajo_tiingo": round(bajo, 4), "dif_bajo_pct": round(100 * db, 2),
                   "barras": len(filas), "fuente_10k": U[fu], "saltos": cub})
    print(f"{t:5} {per:24} {base:8} alto 10K={a10:8.2f} T={alto:9.3f} ({100*da:+6.2f}%)  bajo 10K={b10:7.2f} T={bajo:8.3f} ({100*db:+6.2f}%)  saltos={cub}")
(RAIZ / "data" / "pre2016").mkdir(parents=True, exist_ok=True)
json.dump(salida, open(D + r"\pre2016\cuadre_10k.json", "w", encoding="utf-8"), indent=1)
difs = [abs(x["dif_alto_pct"]) for x in salida] + [abs(x["dif_bajo_pct"]) for x in salida]
print(f"\n{len(salida)} trimestres, {len(difs)} extremos; dentro de 2%: {sum(d <= 2 for d in difs)}; dentro de 5%: {sum(d <= 5 for d in difs)}; max {max(difs):.2f}%")





