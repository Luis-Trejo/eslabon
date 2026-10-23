"""Paquete semanal de la mesa: resumen de silver (rendimientos, volatilidad, volumen relativo) por capa.

Consulta Athena con la CLI de AWS (perfil default, workgroup eslabon) y escribe un markdown en
`data/mesa/paquetes/AAAA-MM-DD-semanal.md` (no va a git: lleva cifras derivadas de datos con licencia de uso
interno; a otros proveedores solo sale este resumen, nunca las barras).

Las barras de silver vienen SIN ajustar: los rendimientos se corrigen con los splits de `acciones_corporativas`
(no con dividendos: son rendimientos de precio).

Uso: .venv\\Scripts\\python.exe scripts\\mesa\\paquete_semanal.py
"""

from __future__ import annotations

import csv
import io
import json
import math
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AWS = ["aws", "--profile", "default", "--region", "us-east-1"]
HORIZONTES = {"1s": 5, "1m": 21, "3m": 63, "12m": 252}

SQL_BARRAS = """
SELECT ticker, fecha, cierre, volumen FROM (
  SELECT ticker, fecha, cierre, volumen,
         row_number() OVER (PARTITION BY ticker ORDER BY fecha DESC) AS rn
  FROM eslabon.barras_diarias WHERE fuente = 'alpaca' AND anio >= {anio}
) WHERE rn <= 260
"""
SQL_SPLITS = """
SELECT ticker, fecha_ex, factor_split FROM eslabon.acciones_corporativas
WHERE fuente = 'alpaca' AND anio >= {anio} AND factor_split IS NOT NULL AND factor_split <> 1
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


def capas() -> dict[str, str]:
    with open(RAIZ / "docs" / "universo-ia-v0.csv", encoding="utf-8") as f:
        return {r["ticker"]: r["capa"] for r in csv.DictReader(f)}


def resumen(barras: list[dict], splits: list[dict]) -> tuple[date, list[dict]]:
    serie = defaultdict(list)
    for b in barras:
        serie[b["ticker"]].append((date.fromisoformat(b["fecha"]), float(b["cierre"]), int(float(b["volumen"] or 0))))
    factores = defaultdict(list)
    for s in splits:
        factores[s["ticker"]].append((date.fromisoformat(s["fecha_ex"]), float(s["factor_split"])))

    # Fecha de corte: la última sesión que tiene la mayoría (una carga parcial no debe dejar fuera al resto).
    conteo = defaultdict(int)
    for v in serie.values():
        conteo[max(d for d, _, _ in v)] += 1
    ultima = max(d for d, n in conteo.items() if n >= 0.8 * len(serie))
    for v in serie.values():
        v[:] = [x for x in v if x[0] <= ultima]
    capa = capas()
    filas = []
    for t, v in serie.items():
        v.sort(reverse=True)  # v[0] = más reciente
        if v[0][0] != ultima:
            continue  # sin dato en la última sesión: se reporta aparte
        fila = {"ticker": t, "capa": capa.get(t, "ETF/otro")}
        for nombre, h in HORIZONTES.items():
            if len(v) <= h:
                fila[nombre] = None
                continue
            f_ant, c_ant, _ = v[h]
            ajuste = math.prod(k for d, k in factores[t] if f_ant < d <= ultima)
            fila[nombre] = v[0][1] / (c_ant / ajuste) - 1
        rets = [math.log(v[i][1] / v[i + 1][1]) for i in range(min(21, len(v) - 1))
                if not any(v[i + 1][0] < d <= v[i][0] for d, _ in factores[t])]
        fila["vol21"] = (sum(r * r for r in rets) / max(len(rets), 1)) ** 0.5 * math.sqrt(252)
        vol_rec = sum(x[2] for x in v[:21]) / 21
        vol_ant = sum(x[2] for x in v[21:84]) / max(len(v[21:84]), 1)
        fila["vol_rel"] = vol_rec / vol_ant if vol_ant else None
        fila["splits_ventana"] = [f"{d} x{k:g}" for d, k in factores[t] if v[min(252, len(v) - 1)][0] < d <= ultima]
        filas.append(fila)
    return ultima, filas


def pct(x) -> str:
    return "—" if x is None else f"{x * 100:+.1f}%"


def markdown(ultima: date, filas: list[dict]) -> str:
    filas.sort(key=lambda f: (f["capa"], f["ticker"]))
    out = [
        f"# Paquete semanal de la mesa — datos propios al {ultima.isoformat()}",
        "",
        "Fuente: `silver.barras_diarias` (Alpaca SIP, cierres sin ajustar corregidos por splits; rendimiento de",
        "precio, sin dividendos). Universo: 72 tickers elegidos HOY (sesgo de selección, L-010): no sirve para",
        "concluir qué funcionó en el pasado, solo para describir el presente.",
        "",
        "| Ticker | Capa | 1 semana | 1 mes | 3 meses | 12 meses | Vol. 21d anual | Volumen 1m / 3m previos |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for f in filas:
        vr = "—" if f["vol_rel"] is None else f"{f['vol_rel']:.2f}x"
        out.append(f"| {f['ticker']} | {f['capa']} | {pct(f['1s'])} | {pct(f['1m'])} | {pct(f['3m'])} | "
                   f"{pct(f['12m'])} | {f['vol21'] * 100:.0f}% | {vr} |")
    con_split = [f"{f['ticker']} ({', '.join(f['splits_ventana'])})" for f in filas if f["splits_ventana"]]
    out += ["", "Splits en los últimos 12 meses (ya corregidos): " + ("; ".join(con_split) or "ninguno")]
    por_capa = defaultdict(list)
    for f in filas:
        if f["1m"] is not None:
            por_capa[f["capa"]].append(f["1m"])
    out += ["", "## Mediana de 1 mes por capa", "", "| Capa | Tickers | Mediana 1 mes |", "|---|---|---|"]
    # Mediana convencional (promedio de los dos centrales si son pares; error detectado por Astra el 2026-10-23).
    for c, xs in sorted(por_capa.items(), key=lambda kv: -statistics.median(kv[1])):
        out.append(f"| {c} | {len(xs)} | {pct(statistics.median(xs))} |")
    return "\n".join(out) + "\n"


def main() -> int:
    anio = date.today().year - 2
    ultima, filas = resumen(athena(SQL_BARRAS.format(anio=anio)), athena(SQL_SPLITS.format(anio=anio)))
    destino = RAIZ / "data" / "mesa" / "paquetes" / f"{ultima.isoformat()}-semanal.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(markdown(ultima, filas), encoding="utf-8")
    print(f"Paquete: {destino} ({len(filas)} tickers al {ultima})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
