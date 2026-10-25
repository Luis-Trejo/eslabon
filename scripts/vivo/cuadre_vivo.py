"""Cuadre honesto del modo en vivo: último precio IEX de las 16:00 ET (guardado por el relay) vs cierre oficial de silver.

Lee `data/vivo/cierre_iex_<dia>.json` (lo escribe el relay; fuera de git) y compara, por ticker, contra el cierre de
`eslabon.barras_diarias` (fuente alpaca = consolidado SIP; tiingo como segunda referencia) del mismo día. Reporta filas,
% dentro de 0.1 % y 0.5 %, diferencia máxima y la lista ordenada. Escribe `data/vivo/cuadre_<dia>.json`.

Precio IEX que se compara (en este orden): `ultimo_1600` (último trade IEX con hora <= 16:00:00 ET, del stream o del
snapshot) y, si no hay, `dailyBar_c` (cierre de la vela diaria IEX del snapshot, sesión regular). Diferencias
esperadas: pequeñas en tickers muy operados; más grandes en los poco operados (en IEX el último trade puede tener
minutos) y nunca cero, porque el cierre oficial es la subasta de la bolsa principal, que no ocurre en IEX.

`--snapshot`: si el relay no corrió ese día, arma el archivo con un snapshot REST `feed=iex` (solo si la vela diaria
IEX del snapshot es de `--dia`; así se puede cuadrar el último día hábil con el mercado cerrado).

Athena: solo SELECT, perfil default. Uso:
  .venv\\Scripts\\python.exe scripts\\vivo\\cuadre_vivo.py --dia 2026-10-23 [--snapshot]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
DIR_VIVO = RAIZ / "data" / "vivo"
UMBRALES = (0.001, 0.005)


def _athena():
    spec = importlib.util.spec_from_file_location("exportar_front", RAIZ / "scripts" / "front" / "exportar.py")
    ex = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ex)
    return ex.Athena()


def sql_cierres(dia: date) -> str:
    return (f"SELECT fuente, ticker, cierre FROM eslabon.barras_diarias WHERE fuente IN ('alpaca', 'tiingo') "
            f"AND anio = {dia.year} AND fecha = date '{dia.isoformat()}'")


def precio_iex(v: dict) -> tuple[float | None, str | None]:
    if (v.get("ultimo_1600") or {}).get("p"):
        return float(v["ultimo_1600"]["p"]), "ultimo_1600"
    if v.get("dailyBar_c"):
        return float(v["dailyBar_c"]), "dailyBar_c"
    return None, None


def cuadrar(registro: dict, filas_silver: list[dict]) -> dict:
    oficial: dict[str, dict[str, float]] = {}
    for r in filas_silver:
        try:
            oficial.setdefault(r["ticker"], {})[r["fuente"]] = float(r["cierre"])
        except (TypeError, ValueError):
            continue
    detalle = []
    for t, v in sorted(registro.get("tickers", {}).items()):
        p, origen = precio_iex(v)
        ref = oficial.get(t, {}).get("alpaca") or oficial.get(t, {}).get("tiingo")
        if p is None or not ref:
            detalle.append({"ticker": t, "iex": p, "oficial": ref, "difPct": None, "origen": origen})
            continue
        detalle.append({"ticker": t, "iex": p, "oficial": ref, "difPct": round((p / ref - 1) * 100, 4), "origen": origen,
                        "hora": (v.get("ultimo_1600") or {}).get("t") if origen == "ultimo_1600" else None})
    con = [d for d in detalle if d["difPct"] is not None]
    con.sort(key=lambda d: abs(d["difPct"]), reverse=True)
    res = {"dia": registro.get("dia"), "filas": len(con), "sinPar": [d["ticker"] for d in detalle if d["difPct"] is None],
           "difMaxPct": abs(con[0]["difPct"]) if con else None, "difMaxTicker": con[0]["ticker"] if con else None,
           "medianaAbsPct": sorted(abs(d["difPct"]) for d in con)[len(con) // 2] if con else None,
           "detalle": con}
    for u in UMBRALES:
        res[f"dentro{u * 100:g}Pct"] = round(100 * sum(1 for d in con if abs(d["difPct"]) < u * 100) / len(con), 1) if con else None
    return res


def registro_desde_snapshot(dia: date) -> dict:
    from eslabon.vivo import config
    from eslabon.vivo.credenciales_locales import credenciales_alpaca
    from eslabon.vivo.estado import Estado
    from eslabon.vivo.relay import Relay

    cfg = config.cargar()
    r = Relay(cfg, credenciales_alpaca(), dir_vivo=None)
    datos = r._snapshot_http(list(cfg.universo))
    e = Estado()
    for s, x in datos.items():
        e.snapshot(s, x)
    return {"dia": dia.isoformat(), "fuente": "IEX snapshot REST", "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "tickers": e.registro_cierre().get(dia.isoformat(), {})}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dia", type=date.fromisoformat, required=True)
    ap.add_argument("--snapshot", action="store_true", help="armar el registro con un snapshot REST si no hay archivo")
    args = ap.parse_args(argv)
    ruta = DIR_VIVO / f"cierre_iex_{args.dia}.json"
    if ruta.exists():
        registro = json.loads(ruta.read_text(encoding="utf-8"))
    elif args.snapshot:
        registro = registro_desde_snapshot(args.dia)
        DIR_VIVO.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        print(f"No existe {ruta} (¿corrió el relay ese día?). Usa --snapshot para armarlo con un snapshot REST.")
        return 1
    if not registro.get("tickers"):
        print(f"El registro de {args.dia} no trae tickers (el snapshot es de otro día).")
        return 1
    athena = _athena()
    res = cuadrar(registro, athena(sql_cierres(args.dia)))
    res["athena"] = athena.resumen()
    (DIR_VIVO / f"cuadre_{args.dia}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Cuadre IEX 16:00 vs cierre oficial (silver alpaca) {args.dia}: {res['filas']} tickers, "
          f"{res['dentro0.1Pct']} % < 0.1 %, {res['dentro0.5Pct']} % < 0.5 %, mediana |dif| {res['medianaAbsPct']} %, "
          f"max {res['difMaxPct']} % ({res['difMaxTicker']}); sin par: {res['sinPar']}")
    for d in res["detalle"][:10]:
        print(f"  {d['ticker']:6s} IEX {d['iex']:>10} oficial {d['oficial']:>10} dif {d['difPct']:+.3f} % ({d['origen']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
