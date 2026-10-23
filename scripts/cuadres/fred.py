"""Cuadres de FRED/ALFRED en silver (`macro_diaria`) — correr después del backfill de FRED y de silver.

    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I scripts\\cuadres\\fred.py

Solo SELECT en Athena (CLI de AWS, perfil `default`, workgroup `eslabon`).

1. **Contra dato propio (otra fuente):** de 2016 a 2026, el cambio diario de DGS10 (valor vigente) contra el
   rendimiento diario de IEF (Tiingo, corregido por splits). Si las tasas suben, el bono baja: la correlación debe ser
   claramente negativa. Criterio: <= -0.70 en todo el periodo (lo esperado es del orden de -0.9; NO VERIFICADO hasta
   correrlo). También por año, para ver si algún tramo se rompe.
2. **Contra sí misma:** T10Y2Y contra DGS10 - DGS2. Ojo: FRED arma T10Y2Y con datos del Tesoro (BC_10YEAR -
   BC_2YEAR), no con H.15, así que puede diferir alguna centésima: se reporta % de días con |dif| <= 0.02 y la
   diferencia máxima (criterio: >= 95 %).
3. **Point-in-time:** filas con `realtime_start < fecha` (conocidas antes de existir) deben ser 0; y cuántas fechas
   se revisaron por serie (de ahí sale la lista de series que sí se revisan, para docs/investigacion/17-fred.md).

Escribe `data/cuadres/fred-AAAA-MM-DD.json` (no va a git) e imprime un resumen ASCII.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import math
import subprocess
import time
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AWS = ["aws", "--profile", "default", "--region", "us-east-1"]
CRITERIO_CORR = -0.70
TOLERANCIA_PENDIENTE = 0.02
CRITERIO_PENDIENTE = 0.95

SQL_VIGENTE = """
SELECT serie, CAST(fecha AS varchar) AS fecha, valor FROM eslabon.macro_diaria
WHERE serie IN ({series}) AND realtime_end = DATE '9999-12-31' AND valor IS NOT NULL
  AND fecha >= DATE '2016-01-01'
"""

SQL_IEF = """
SELECT CAST(b.fecha AS varchar) AS fecha, b.cierre, coalesce(s.factor, 1.0) AS factor
FROM eslabon.barras_diarias b
LEFT JOIN (
  SELECT fecha_ex, exp(sum(ln(factor_split))) AS factor FROM eslabon.acciones_corporativas
  WHERE fuente = 'tiingo' AND ticker = 'IEF' AND anio >= 2016 AND tipo IN ('split', 'split_inverso')
  GROUP BY fecha_ex
) s ON s.fecha_ex = b.fecha
WHERE b.fuente = 'tiingo' AND b.ticker = 'IEF' AND b.anio >= 2016
ORDER BY b.fecha
"""

SQL_PIT = """
SELECT serie, count(*) AS filas, count_if(realtime_start < fecha) AS imposibles,
       count(DISTINCT fecha) AS fechas, CAST(min(realtime_start) AS varchar) AS primer_realtime_start,
       CAST(min(fecha) AS varchar) AS primera_fecha
FROM eslabon.macro_diaria GROUP BY serie ORDER BY serie
"""

SQL_REVISADAS = """
SELECT serie, count(*) AS fechas_revisadas FROM (
  SELECT serie, fecha FROM eslabon.macro_diaria WHERE valor IS NOT NULL
  GROUP BY serie, fecha HAVING count(DISTINCT valor) > 1
) GROUP BY serie ORDER BY serie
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
def pearson(x: list[float], y: list[float]) -> float | None:
    n = len(x)
    if n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else None


def pares_tasa_bono(tasa: dict[str, float], ief: list[dict]) -> list[tuple[str, float, float]]:
    """(fecha, cambio de la tasa en puntos, rendimiento de IEF) entre sesiones consecutivas de IEF que tienen tasa
    en las dos puntas. `ief`: filas ordenadas con fecha, cierre crudo y factor de split del día."""
    salida = []
    previo = None
    for f in ief:
        fecha, cierre, factor = f["fecha"], float(f["cierre"]), float(f["factor"] or 1.0)
        if previo is not None and fecha in tasa and previo[0] in tasa and previo[1] > 0:
            salida.append((fecha, tasa[fecha] - tasa[previo[0]], cierre * factor / previo[1] - 1))
        previo = (fecha, cierre)
    return salida


def evaluar_dgs10_ief(tasa: dict[str, float], ief: list[dict], criterio: float = CRITERIO_CORR) -> dict:
    pares = pares_tasa_bono(tasa, ief)
    corr = pearson([p[1] for p in pares], [p[2] for p in pares])
    por_anio: dict[str, list] = defaultdict(list)
    for p in pares:
        por_anio[p[0][:4]].append(p)
    return {
        "dias": len(pares),
        "desde": pares[0][0] if pares else None,
        "hasta": pares[-1][0] if pares else None,
        "correlacion": None if corr is None else round(corr, 4),
        "criterio": f"<= {criterio}",
        "pasa": corr is not None and corr <= criterio,
        "por_anio": {a: {"dias": len(v), "correlacion": (lambda c: None if c is None else round(c, 4))(
            pearson([p[1] for p in v], [p[2] for p in v]))} for a, v in sorted(por_anio.items())},
    }


def evaluar_pendiente(dgs10: dict[str, float], dgs2: dict[str, float], t10y2y: dict[str, float],
                      tolerancia: float = TOLERANCIA_PENDIENTE, criterio: float = CRITERIO_PENDIENTE) -> dict:
    difs = [(f, abs(t10y2y[f] - (dgs10[f] - dgs2[f]))) for f in sorted(t10y2y) if f in dgs10 and f in dgs2]
    if not difs:
        return {"dias": 0, "pasa": False}
    dentro = sum(1 for _, d in difs if d <= tolerancia + 1e-9)
    peor = max(difs, key=lambda x: x[1])
    return {"dias": len(difs), "pct_dentro": round(100 * dentro / len(difs), 3), "tolerancia": tolerancia,
            "dif_max": round(peor[1], 4), "fecha_dif_max": peor[0], "pasa": dentro / len(difs) >= criterio}


def main() -> int:
    vig = athena(SQL_VIGENTE.format(series="'DGS10', 'DGS2', 'T10Y2Y'"))
    series: dict[str, dict[str, float]] = defaultdict(dict)
    for f in vig:
        series[f["serie"]][f["fecha"]] = float(f["valor"])
    c1 = evaluar_dgs10_ief(series["DGS10"], athena(SQL_IEF))
    c2 = evaluar_pendiente(series["DGS10"], series["DGS2"], series["T10Y2Y"])
    pit = athena(SQL_PIT)
    revisadas = {r["serie"]: int(r["fechas_revisadas"]) for r in athena(SQL_REVISADAS)}
    for r in pit:
        r["fechas_revisadas"] = revisadas.get(r["serie"], 0)
    imposibles = sum(int(r["imposibles"]) for r in pit)
    reporte = {"ejecutado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "dgs10_vs_ief": c1, "t10y2y_vs_dgs10_menos_dgs2": c2,
               "point_in_time": {"imposibles": imposibles, "por_serie": pit}}
    salida = RAIZ / "data" / "cuadres" / f"fred-{dt.date.today()}.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(reporte, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"DGS10 vs IEF: {c1['dias']} dias, correlacion {c1['correlacion']} -> {'PASA' if c1['pasa'] else 'NO PASA'}")
    print(f"T10Y2Y vs DGS10-DGS2: {c2.get('dias')} dias, {c2.get('pct_dentro')} % con |dif| <= 0.02, "
          f"dif. max {c2.get('dif_max')} -> {'PASA' if c2['pasa'] else 'NO PASA'}")
    print(f"Point-in-time: {imposibles} filas conocidas antes de su fecha (debe ser 0). Reporte: {salida}")
    print("Fechas revisadas por serie: " + ", ".join(f"{r['serie']}={r['fechas_revisadas']}" for r in pit))
    return 0 if c1["pasa"] and c2["pasa"] and imposibles == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
