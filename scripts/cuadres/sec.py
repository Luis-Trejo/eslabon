"""Cuadres de SEC en silver (`sec_filings`, `sec_hechos_xbrl`, `sec_form4`) — correr después de la carga y de silver.

    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I scripts\\cuadres\\sec.py

Solo SELECT en Athena (CLI de AWS, perfil `default`, workgroup `eslabon`).

1. **XBRL contra 10-K conocido:** ingresos anuales de la primera publicación contra la cifra leída del documento del
   10-K (no de XBRL): NVIDIA año fiscal 2024 y Microsoft año fiscal 2024. Diferencia debe ser 0.
2. **Form 4:** ninguna fecha de presentación anterior a la de operación. Cada caso se lista: se revisa a mano (L-016).
3. **Horas:** el `filed` de XBRL contra la fecha del filing (mismo `accn`), y el `acceptanceDateTime` del JSON contra la
   hora oficial del encabezado (L-029): se reporta cuántas horas de diferencia hay; no decide nada, la oficial manda.
4. **Point-in-time:** filings con hora oficial y hechos revisados por ticker (informativo).

Escribe `data/cuadres/sec-AAAA-MM-DD.json` (no va a git) e imprime un resumen ASCII.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]

# EVIDENCIA: cifra leída del documento del 10-K el 2026-11-01 (ver docs/investigacion/21-sec-banxico-openfigi.md).
CONOCIDOS = [
    {"ticker": "NVDA", "concepto": "Revenues", "inicio": "2023-01-30", "fin": "2024-01-28", "valor": 60_922_000_000.0,
     "accn": "0001045810-24-000029",
     "fuente": "https://www.sec.gov/Archives/edgar/data/1045810/000104581024000029/nvda-20240128.htm"},
    {"ticker": "MSFT", "concepto": "RevenueFromContractWithCustomerExcludingAssessedTax", "inicio": "2023-07-01",
     "fin": "2024-06-30", "valor": 245_122_000_000.0, "accn": "0000950170-24-087843",
     "fuente": "https://www.sec.gov/Archives/edgar/data/789019/000095017024087843/msft-20240630.htm"},
]

SQL_XBRL = """
SELECT ticker, concepto, CAST(inicio AS varchar) AS inicio, CAST(fin AS varchar) AS fin, valor, accn,
       CAST(filed AS varchar) AS filed, forma
FROM eslabon.sec_hechos_xbrl
WHERE taxonomia = 'us-gaap' AND es_primera_publicacion AND unidad = 'USD'
  AND ({condiciones})
"""

SQL_FORM4 = """
SELECT ticker, accn, forma, CAST(fecha_operacion AS varchar) AS fecha_operacion,
       CAST(fecha_presentacion AS varchar) AS fecha_presentacion
FROM eslabon.sec_form4
WHERE fecha_presentacion < fecha_operacion
ORDER BY ticker, fecha_presentacion
"""

SQL_FORM4_TOTAL = """
SELECT count(*) AS filas, count(DISTINCT accn) AS filings, count_if(fecha_operacion IS NULL) AS sin_fecha_operacion,
       count_if(fecha_presentacion IS NULL) AS sin_fecha_presentacion, count_if(NOT emisor_coincide) AS emisor_distinto,
       approx_percentile(date_diff('day', fecha_operacion, fecha_presentacion), 0.5) AS mediana_dias_a_presentar,
       approx_percentile(date_diff('day', fecha_operacion, fecha_presentacion), 0.99) AS p99_dias_a_presentar
FROM eslabon.sec_form4
"""

SQL_FILED = """
SELECT count(*) AS hechos, count_if(f.fecha_presentacion IS NULL) AS sin_filing,
       count_if(f.fecha_presentacion IS NOT NULL AND f.fecha_presentacion <> h.filed) AS filed_distinto
FROM eslabon.sec_hechos_xbrl h
LEFT JOIN eslabon.sec_filings f ON f.ticker = h.ticker AND f.accn = h.accn
"""

SQL_HORAS = """
SELECT date_diff('minute', aceptacion_oficial,
                 CAST(from_iso8601_timestamp(aceptacion_json_crudo) AS timestamp)) AS minutos, count(*) AS filings
FROM eslabon.sec_filings
WHERE aceptacion_oficial IS NOT NULL AND aceptacion_json_crudo IS NOT NULL AND aceptacion_json_crudo <> ''
GROUP BY 1 ORDER BY 2 DESC
"""

SQL_PIT = """
SELECT ticker, count(*) AS filings, count_if(conocido_desde_fuente = 'encabezado') AS con_hora_oficial
FROM eslabon.sec_filings GROUP BY ticker ORDER BY ticker
"""


def _athena():
    spec = importlib.util.spec_from_file_location("cuadre_fred", RAIZ / "scripts" / "cuadres" / "fred.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.athena


# ------------------------------------------------------------------ lógica pura (con pruebas)
def condiciones_xbrl(conocidos: list[dict]) -> str:
    return " OR ".join(f"(ticker = '{c['ticker']}' AND concepto = '{c['concepto']}' AND inicio = DATE '{c['inicio']}' "
                       f"AND fin = DATE '{c['fin']}')" for c in conocidos)


def evaluar_xbrl(filas: list[dict], conocidos: list[dict] = CONOCIDOS) -> dict:
    """Primera publicación en silver contra la cifra del documento: diferencia exacta y mismo accn."""
    detalle = []
    for c in conocidos:
        f = [x for x in filas if x["ticker"] == c["ticker"] and x["concepto"] == c["concepto"]
             and x["inicio"] == c["inicio"] and x["fin"] == c["fin"]]
        if len(f) != 1:
            detalle.append({"ticker": c["ticker"], "pasa": False, "motivo": f"{len(f)} filas de primera publicación"})
            continue
        valor = float(f[0]["valor"])
        dif = valor - c["valor"]
        detalle.append({"ticker": c["ticker"], "concepto": c["concepto"], "valor_silver": valor, "valor_10k": c["valor"],
                        "dif": dif, "dif_pct": round(100 * abs(dif) / c["valor"], 6), "accn": f[0]["accn"],
                        "accn_esperado": c["accn"], "pasa": dif == 0 and f[0]["accn"] == c["accn"]})
    return {"comparados": len(conocidos), "dif_max_pct": max((d.get("dif_pct", 100.0) for d in detalle), default=None),
            "pasa": all(d["pasa"] for d in detalle), "detalle": detalle}


def evaluar_form4(imposibles: list[dict], total: dict) -> dict:
    filas = int(total.get("filas") or 0)
    return {"filas": filas, "filings": int(total.get("filings") or 0),
            "presentado_antes_de_operar": len(imposibles), "casos": imposibles[:50],
            "por_ticker": dict(Counter(f["ticker"] for f in imposibles)),
            "sin_fecha_operacion": int(total.get("sin_fecha_operacion") or 0),
            "sin_fecha_presentacion": int(total.get("sin_fecha_presentacion") or 0),
            "emisor_distinto": int(total.get("emisor_distinto") or 0),
            "mediana_dias_a_presentar": total.get("mediana_dias_a_presentar"),
            "p99_dias_a_presentar": total.get("p99_dias_a_presentar"),
            "pasa": filas > 0 and not imposibles}


def evaluar_filed(fila: dict) -> dict:
    hechos, sin_filing, distinto = (int(fila.get(k) or 0) for k in ("hechos", "sin_filing", "filed_distinto"))
    con_filing = hechos - sin_filing
    return {"hechos": hechos, "sin_filing": sin_filing, "filed_distinto": distinto,
            "pct_igual": round(100 * (con_filing - distinto) / con_filing, 4) if con_filing else None,
            "pasa": hechos > 0 and distinto == 0}


def evaluar_horas(filas: list[dict]) -> dict:
    """Minutos entre el JSON y el encabezado. +0 = el JSON es la hora UTC correcta. Es informativo (L-029)."""
    distribucion = {int(f["minutos"]): int(f["filings"]) for f in filas}
    total = sum(distribucion.values())
    return {"filings": total, "minutos_json_menos_encabezado": distribucion,
            "pct_exacto": round(100 * distribucion.get(0, 0) / total, 3) if total else None}


def main() -> int:
    athena = _athena()
    c1 = evaluar_xbrl(athena(SQL_XBRL.format(condiciones=condiciones_xbrl(CONOCIDOS))))
    c2 = evaluar_form4(athena(SQL_FORM4), athena(SQL_FORM4_TOTAL)[0])
    c3 = evaluar_filed(athena(SQL_FILED)[0])
    c4 = evaluar_horas(athena(SQL_HORAS))
    pit = athena(SQL_PIT)
    reporte = {"ejecutado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "xbrl_vs_10k": c1,
               "form4_fechas": c2, "filed_vs_filing": c3, "json_vs_encabezado": c4, "point_in_time": pit}
    salida = RAIZ / "data" / "cuadres" / f"sec-{dt.date.today()}.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(reporte, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"XBRL vs 10-K: {c1['comparados']} comparados, dif. max {c1['dif_max_pct']} % -> {'PASA' if c1['pasa'] else 'NO PASA'}")
    print(f"Form 4: {c2['filas']} operaciones de {c2['filings']} filings; {c2['presentado_antes_de_operar']} presentados "
          f"antes de operar -> {'PASA' if c2['pasa'] else 'NO PASA (revisar cada caso)'}")
    print(f"XBRL filed vs fecha del filing: {c3['hechos']} hechos, {c3['pct_igual']} % iguales, {c3['filed_distinto']} "
          f"distintos, {c3['sin_filing']} sin filing -> {'PASA' if c3['pasa'] else 'NO PASA'}")
    print(f"JSON vs encabezado (informativo): {c4['filings']} filings, {c4['pct_exacto']} % exactos; ver reporte: {salida}")
    return 0 if c1["pasa"] and c2["pasa"] and c3["pasa"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
