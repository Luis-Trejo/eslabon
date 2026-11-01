"""Cuadres del FIX de Banxico en silver (`macro_diaria`) — correr después de las cargas de Banxico y FRED, y de silver.

    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I scripts\\cuadres\\banxico.py

Solo SELECT en Athena (CLI de AWS, perfil `default`, workgroup `eslabon`).

1. **Contra otra fuente:** FIX (SF43718) contra DEXMXUS de FRED (Fed H.10, tasa de compra al mediodía en Nueva York, mismo
   par). No son la misma medida ni a la misma hora (12:00 CDMX contra mediodía NY), así que se reporta la diferencia:
   % de días con |dif| <= 1 %, media, percentil 99 y máximo. Criterio: >= 98 % (NO VERIFICADO hasta correrlo).
2. **Contra sí mismo:** la regla de Banxico dice que "para pagos" (SF60653) de la fecha D es el FIX de dos días hábiles
   bancarios antes (uno para llegar al DOF, otro para usarse). Ejemplo real en la página: FIX del 26/10/2026 = 18.5798 =
   "para pagos" del 28/10/2026. Criterio: >= 99 % de coincidencia exacta; por década, porque la regla puede haber cambiado.
3. **Point-in-time:** filas conocidas antes de su fecha = 0; y `realtime_start` del FIX siempre posterior a su fecha
   (publicación en el DOF); rezago máximo en días (una semana santa no pasa de ~5).

Escribe `data/cuadres/banxico-AAAA-MM-DD.json` (no va a git) e imprime un resumen ASCII.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
TOLERANCIA_PCT = 1.0
CRITERIO_FUENTES = 0.98
CRITERIO_PARA_PAGOS = 0.99

SQL_VIGENTE = """
SELECT serie, CAST(fecha AS varchar) AS fecha, valor FROM eslabon.macro_diaria
WHERE serie IN ('SF43718', 'SF60653', 'DEXMXUS') AND realtime_end = DATE '9999-12-31' AND valor IS NOT NULL
"""

SQL_PIT = """
SELECT serie, count(*) AS filas, count_if(realtime_start < fecha) AS imposibles,
       count_if(realtime_start = fecha) AS mismo_dia, max(date_diff('day', fecha, realtime_start)) AS rezago_max_dias,
       CAST(min(fecha) AS varchar) AS primera_fecha, CAST(max(fecha) AS varchar) AS ultima_fecha
FROM eslabon.macro_diaria WHERE serie IN ('SF43718', 'SF60653') GROUP BY serie ORDER BY serie
"""


def _athena():
    spec = importlib.util.spec_from_file_location("cuadre_fred", RAIZ / "scripts" / "cuadres" / "fred.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.athena


# ------------------------------------------------------------------ lógica pura (con pruebas)
def evaluar_fix_contra_fred(fix: dict[str, float], dex: dict[str, float], tolerancia: float = TOLERANCIA_PCT,
                            criterio: float = CRITERIO_FUENTES) -> dict:
    difs = sorted((abs(fix[f] / dex[f] - 1) * 100, f) for f in fix if f in dex and dex[f] > 0)
    if not difs:
        return {"dias": 0, "pasa": False}
    dentro = sum(1 for d, _ in difs if d <= tolerancia)
    p99 = difs[min(len(difs) - 1, int(len(difs) * 0.99))][0]
    media = sum(d for d, _ in difs) / len(difs)
    return {"dias": len(difs), "pct_dentro": round(100 * dentro / len(difs), 3), "tolerancia_pct": tolerancia,
            "dif_media_pct": round(media, 4), "dif_p99_pct": round(p99, 4), "dif_max_pct": round(difs[-1][0], 4),
            "fecha_dif_max": difs[-1][1], "peores": [{"fecha": f, "dif_pct": round(d, 3)} for d, f in difs[-10:]],
            "pasa": dentro / len(difs) >= criterio}


def evaluar_para_pagos(fix: dict[str, float], pagos: dict[str, float], criterio: float = CRITERIO_PARA_PAGOS) -> dict:
    """SF60653(D) contra SF43718 de dos filas antes de D en el calendario bancario de la propia serie FIX."""
    fechas = sorted(fix)
    comparados, iguales = 0, 0
    por_decada: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    primera_diferencia = None
    for i in range(2, len(fechas)):
        f = fechas[i]
        if f not in pagos:
            continue
        comparados += 1
        igual = abs(pagos[f] - fix[fechas[i - 2]]) < 0.00005
        iguales += igual
        d = por_decada[f[:3] + "0s"]
        d[0] += 1
        d[1] += igual
        if not igual and f >= "2000":
            primera_diferencia = primera_diferencia or f
    return {"comparados": comparados, "iguales": iguales,
            "pct_igual": round(100 * iguales / comparados, 3) if comparados else None,
            "por_decada": {k: round(100 * v[1] / v[0], 2) for k, v in sorted(por_decada.items())},
            "primera_diferencia_desde_2000": primera_diferencia,
            "pasa": comparados > 0 and iguales / comparados >= criterio}


def evaluar_pit(filas: list[dict]) -> dict:
    por = {f["serie"]: f for f in filas}
    fix = por.get("SF43718", {})
    imposibles = sum(int(f["imposibles"]) for f in filas)
    return {"imposibles": imposibles, "fix_mismo_dia": int(fix.get("mismo_dia") or 0),
            "fix_rezago_max_dias": int(fix.get("rezago_max_dias") or 0), "por_serie": filas,
            "pasa": bool(fix) and imposibles == 0 and int(fix.get("mismo_dia") or 0) == 0}


def main() -> int:
    athena = _athena()
    series: dict[str, dict[str, float]] = defaultdict(dict)
    for f in athena(SQL_VIGENTE):
        series[f["serie"]][f["fecha"]] = float(f["valor"])
    c1 = evaluar_fix_contra_fred(series["SF43718"], series["DEXMXUS"])
    c2 = evaluar_para_pagos(series["SF43718"], series["SF60653"])
    c3 = evaluar_pit(athena(SQL_PIT))
    reporte = {"ejecutado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "fix_vs_dexmxus": c1,
               "para_pagos_vs_fix": c2, "point_in_time": c3}
    salida = RAIZ / "data" / "cuadres" / f"banxico-{dt.date.today()}.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(reporte, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"FIX vs DEXMXUS: {c1.get('dias')} dias, {c1.get('pct_dentro')} % con |dif| <= {TOLERANCIA_PCT} %, media "
          f"{c1.get('dif_media_pct')} %, p99 {c1.get('dif_p99_pct')} %, max {c1.get('dif_max_pct')} % "
          f"({c1.get('fecha_dif_max')}) -> {'PASA' if c1['pasa'] else 'NO PASA'}")
    print(f"Para pagos = FIX de 2 dias habiles antes: {c2['comparados']} dias, {c2['pct_igual']} % iguales; por decada "
          f"{c2['por_decada']} -> {'PASA' if c2['pasa'] else 'NO PASA'}")
    print(f"Point-in-time: {c3['imposibles']} imposibles, FIX conocido el mismo dia {c3['fix_mismo_dia']} (debe ser 0), "
          f"rezago max {c3['fix_rezago_max_dias']} dias -> {'PASA' if c3['pasa'] else 'NO PASA'}. Reporte: {salida}")
    return 0 if c1["pasa"] and c2["pasa"] and c3["pasa"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
