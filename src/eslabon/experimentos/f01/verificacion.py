"""Verificación de la serie (pre-registro §2): serie histórica reconstruida vs comunicados mensuales.

Si la diferencia máxima supera 0.5 %, el pre-registro manda usar solo los comunicados.
Nota: en `data/archivo/taiwan/ir/ingresos_mensuales_15.csv` TSMC (2330) solo tiene filas `serie_historica` (246,
Excel IR bajado el 2026-10-22); las 69 `comunicado_mensual` son de Delta y las 177 de Hon Hai. La comparación útil
es la serie de TSMC contra los comunicados de pr.tsmc.com.
"""

from __future__ import annotations

import csv
from pathlib import Path

UMBRAL = 0.005


def serie_historica_tsmc(ruta_csv: Path) -> dict[str, float]:
    """periodo -> ingreso en millones de NT$ (código 2330)."""
    out = {}
    with open(ruta_csv, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["codigo"] == "2330":
                out[r["periodo"]] = int(r["ingreso_twd_miles"]) / 1000
    return out


def mayores_diferencias(historica: dict[str, float], comunicados: dict[str, float], n: int = 5) -> list[dict]:
    difs = [{"periodo": p, "historica": historica[p], "comunicado": v, "dif_pct": round(100 * (historica[p] / v - 1), 4)}
            for p, v in comunicados.items() if v and p in historica]
    return sorted(difs, key=lambda d: -abs(d["dif_pct"]))[:n]


def comparar(historica: dict[str, float], comunicados: dict[str, float]) -> dict:
    comunes = sorted(set(historica) & {p for p, v in comunicados.items() if v is not None})
    difs = [(p, abs(historica[p] / comunicados[p] - 1)) for p in comunes if comunicados[p]]
    peor = max(difs, key=lambda x: x[1]) if difs else (None, None)
    return {"n_comparados": len(difs), "dif_max": peor[1], "periodo_dif_max": peor[0],
            "supera_umbral": (peor[1] or 0) > UMBRAL if difs else None,
            "decision": ("sin_comparacion" if not difs else
                         "usar_solo_comunicados" if peor[1] > UMBRAL else "serie_historica_aceptable")}
