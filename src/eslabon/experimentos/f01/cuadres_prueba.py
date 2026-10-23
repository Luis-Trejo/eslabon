"""Cuadres de la prueba F01 (NORTE: "cuadrar siempre"). Independiente de `prueba.py` a propósito: recalcula
rendimientos con OTRO método (precio ajustado hacia atrás, estilo CRSP, en vez de índice hacia adelante) y b con
`numpy.linalg.lstsq` directo, sin reutilizar `indice_total`, `variables` ni `ols_hac`.

Uso:
    $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe -m eslabon.experimentos.f01.cuadres_prueba datos
    $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe -m eslabon.experimentos.f01.cuadres_prueba b

Salida: data/f01/resultados/cuadres_datos.json y cuadres_b.json.
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[4]
DATA = RAIZ / "data" / "f01"
RES = DATA / "resultados"
UMBRAL_PB = 50.0


def ajustado_hacia_atras(cierres: pd.Series, acciones: pd.DataFrame) -> pd.Series:
    """Precio ajustado hacia atrás: cada acción en la fecha ex t multiplica todos los precios ANTERIORES a t por
    1 / (f_t * (1 + D_t / P_t)), de modo que adj_t / adj_{t-1} = f_t * (P_t + D_t) / P_{t-1}."""
    c = cierres.sort_index()
    fac = pd.Series(1.0, index=c.index)
    for _, a in acciones.iterrows():
        t = pd.Timestamp(a["fecha_ex"])
        if t not in c.index:
            raise ValueError(f"fecha ex {t.date()} no es sesión con precio")
        i = c.index.get_loc(t)
        if i == 0:
            continue
        p_prev = c.iloc[i - 1]
        f = float(a["factor_split"]) if pd.notna(a["factor_split"]) else 1.0
        d = float(a["dividendo"]) if pd.notna(a["dividendo"]) else 0.0
        # rendimiento total en t = f*(P_t + D)/P_prev  ->  ajustar P_prev a P_prev/(f*(1 + D/P_t))
        fac.iloc[:i] *= 1.0 / (f * (1.0 + d / c.iloc[i]))
    return c * fac


def series(fuente: str, acciones_fuente: str | None = None) -> pd.DataFrame:
    b = pd.read_csv(DATA / "precios" / "barras.csv", parse_dates=["fecha"])
    a = pd.read_csv(DATA / "precios" / "acciones.csv", parse_dates=["fecha_ex"])
    a = a[a.fuente == (acciones_fuente or fuente)]
    p = b[b.fuente == fuente].pivot(index="fecha", columns="ticker", values="cierre").dropna()
    return pd.DataFrame({t: ajustado_hacia_atras(p[t], a[a.ticker == t]) for t in p.columns})


def eventos() -> pd.DataFrame:
    e = pd.read_csv(DATA / "eventos.csv")
    e = e[~e.excluido.astype(bool)].copy()
    e["t0"] = pd.to_datetime(e.t0)
    e["tramo"] = np.where(e.periodo <= "2021-12", "entrenamiento", "validacion")
    return e.sort_values("t0").reset_index(drop=True)


def ventanas(adj: pd.DataFrame, ev: pd.DataFrame, h: int = 21) -> pd.DataFrame:
    filas = []
    for _, r in ev.iterrows():
        i = adj.index.get_loc(r.t0)
        f = {"periodo": r.periodo, "tramo": r.tramo}
        for nombre, (a, b) in {"Y": (i - 1, i + h - 1), "C": (i - 22, i - 1)}.items():
            for t in ("SOXX", "SPY", "SMH"):
                f[f"{nombre}_{t}"] = (adj[t].iloc[b] / adj[t].iloc[a] - 1) if 0 <= a and b < len(adj) else np.nan
        filas.append(f)
    return pd.DataFrame(filas)


def cuadre_datos() -> dict:
    import exchange_calendars as xc

    ev = eventos()
    al, ti = series("alpaca"), series("tiingo")
    out: dict = {}

    # 1. Sesiones de precios == sesiones XNYS; t0 son sesiones
    cal = xc.get_calendar("XNYS")
    xnys = pd.DatetimeIndex(cal.sessions_in_range(al.index[0], al.index[-1])).tz_localize(None)
    out["sesiones"] = {"alpaca": len(al), "tiingo": len(ti), "xnys": len(xnys),
                       "alpaca_igual_xnys": bool(al.index.equals(xnys)), "tiingo_igual_xnys": bool(ti.index.equals(xnys)),
                       "ultima_sesion": str(al.index[-1].date())}
    out["t0_es_sesion_xnys"] = {"si": int(ev.t0.isin(xnys).sum()), "de": len(ev)}

    # 2. Traslape de ventanas Y (cierre t0-1 -> t0+20): solo con el vecino inmediato (supuesto de HAC con 1 rezago)
    pos = np.array([xnys.get_loc(t) for t in ev.t0])
    gaps = np.diff(pos)
    out["traslape"] = {
        "separacion_sesiones_min": int(gaps.min()), "max": int(gaps.max()), "mediana": float(np.median(gaps)),
        "pares_consecutivos_que_se_traslapan": int((gaps < 21).sum()), "pares": len(gaps),
        "traslape_con_evento_i+2": int(((pos[2:] - pos[:-2]) < 21).sum()),
        "fraccion_sesiones_cubiertas_por_ventanas_reales": float(
            len({p + k for p in pos for k in range(0, 21)}) / (pos[-1] + 21 - pos[0])),
    }

    # 3. Alpaca vs Tiingo por ventana (cada fuente con sus propias acciones corporativas)
    va, vt = ventanas(al, ev), ventanas(ti, ev)
    comp = {}
    for col in ["Y_SOXX", "Y_SPY", "C_SOXX", "C_SPY", "Y_SMH", "C_SMH"]:
        d = ((va[col] - vt[col]) * 1e4).abs().dropna()
        malas = va.loc[d[d > UMBRAL_PB].index, "periodo"].tolist()
        comp[col] = {"n": int(d.size), "max_pb": round(float(d.max()), 2), "mediana_pb": round(float(d.median()), 3),
                     "ventanas_mayor_50pb": malas,
                     "detalle_mayor_50pb": [{"periodo": va.loc[i, "periodo"], "alpaca": round(float(va.loc[i, col]), 5),
                                             "tiingo": round(float(vt.loc[i, col]), 5), "dif_pb": round(float(d[i]), 1)}
                                            for i in d[d > UMBRAL_PB].index]}
    out["alpaca_vs_tiingo_ventanas"] = comp

    # 4. Acciones corporativas: dividendos y splits de una fuente contra la otra
    a = pd.read_csv(DATA / "precios" / "acciones.csv")
    piv = a.pivot_table(index=["ticker", "fecha_ex", "tipo"], columns="fuente",
                        values=["dividendo", "factor_split"], aggfunc="first")
    div = piv["dividendo"].xs("dividendo", level="tipo")
    spl = piv["factor_split"][piv.index.get_level_values("tipo") == "split"]
    solo_una = div[div.isna().any(axis=1)]
    ambas = div.dropna()
    out["acciones_corporativas"] = {
        "dividendos_en_ambas": int(len(ambas)),
        "dividendos_dif_max_usd": float((ambas.alpaca - ambas.tiingo).abs().max()),
        "dividendos_solo_en_una_fuente": [{"ticker": i[0], "fecha_ex": i[1],
                                           "alpaca": None if pd.isna(r.alpaca) else float(r.alpaca),
                                           "tiingo": None if pd.isna(r.tiingo) else float(r.tiingo)}
                                          for i, r in solo_una.iterrows()],
        # muestra: el primer dividendo de 2023 de SPY, de 2024 de SOXX y de 2022 de SMH
        "muestra_dividendos": [{"ticker": i[0], "fecha_ex": i[1], "alpaca": float(r.alpaca), "tiingo": float(r.tiingo)}
                               for t, anio in (("SPY", "2023"), ("SOXX", "2024"), ("SMH", "2022"))
                               for i, r in ambas[(ambas.index.get_level_values(0) == t)
                                                 & ambas.index.get_level_values(1).str.startswith(anio)]
                               .head(1).iterrows()],
        "splits": [{"ticker": i[0], "fecha_ex": i[1], "alpaca": r.get("alpaca"), "tiingo": r.get("tiingo")}
                   for i, r in spl.iterrows()],
    }
    # Precio crudo alrededor de cada split (que de verdad sean cierres SIN ajustar en ambas fuentes)
    b = pd.read_csv(DATA / "precios" / "barras.csv", parse_dates=["fecha"])
    crudo = {}
    for (t, f, _), _r in spl.iterrows():
        sub = b[(b.ticker == t)].pivot(index="fecha", columns="fuente", values="cierre")
        i = sub.index.get_loc(pd.Timestamp(f))
        crudo[f"{t} {f}"] = {str(k.date()): v for k, v in sub.iloc[i - 1:i + 1].to_dict("index").items()}
    out["cierres_alrededor_de_splits"] = crudo

    # 5. Impacto en ventanas del dividendo que falta en una fuente
    out["ventanas_afectadas_por_dividendo_faltante"] = []
    for x in out["acciones_corporativas"]["dividendos_solo_en_una_fuente"]:
        fx = pd.Timestamp(x["fecha_ex"])
        for _, r in ev.iterrows():
            i = xnys.get_loc(r.t0)
            if xnys[i - 1] < fx <= xnys[min(i + 20, len(xnys) - 1)]:
                out["ventanas_afectadas_por_dividendo_faltante"].append({"dividendo": x, "evento": r.periodo,
                                                                        "ventana": "Y", "tramo": r.tramo})
            if xnys[i - 22] < fx <= xnys[i - 1]:
                out["ventanas_afectadas_por_dividendo_faltante"].append({"dividendo": x, "evento": r.periodo,
                                                                        "ventana": "C", "tramo": r.tramo})
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "cuadres_datos.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return out


def b_lstsq(adj: pd.DataFrame, ev: pd.DataFrame, media: float, desv: float, etf: str = "SOXX") -> dict:
    v = ventanas(adj, ev)
    y = v[f"Y_{etf}"] - v["Y_SPY"]
    c = v[f"C_{etf}"] - v["C_SPY"]
    s = (ev.S.astype(float) - media) / desv
    out = {}
    for tramo in ("entrenamiento", "validacion"):
        m = (ev.tramo == tramo) & y.notna() & c.notna()
        X = np.column_stack([np.ones(m.sum()), s[m], c[m]])
        coef, *_ = np.linalg.lstsq(X, y[m].to_numpy(), rcond=None)
        out[tramo] = {"n": int(m.sum()), "a": float(coef[0]), "b": float(coef[1]), "c": float(coef[2])}
    return out


def cuadre_b() -> dict:
    ev = eventos()
    s_tr = ev.loc[ev.tramo == "entrenamiento", "S"].astype(float)
    media, desv = float(s_tr.mean()), float(s_tr.std(ddof=1))
    principal = json.loads((RES / "prueba.json").read_text(encoding="utf-8"))
    alt = b_lstsq(series("alpaca"), ev, media, desv)
    out = {"estandarizacion_recalculada": {"media": media, "desviacion": desv},
           "estandarizacion_principal": principal["estandarizacion"],
           "estandarizacion_resumen_json": json.loads((DATA / "resumen.json").read_text(encoding="utf-8"))["entrenamiento_S"],
           "lstsq_alpaca_ajuste_hacia_atras": alt,
           "principal": {t: {k: principal["primaria"][t][k] for k in ("n", "a", "b", "c")}
                         for t in ("entrenamiento", "validacion")}}
    out["dif_b_validacion"] = abs(alt["validacion"]["b"] - principal["primaria"]["validacion"]["b"])
    out["dif_b_entrenamiento"] = abs(alt["entrenamiento"]["b"] - principal["primaria"]["entrenamiento"]["b"])
    # Robustez de fuente: misma regresión con precios y acciones de Tiingo
    out["lstsq_tiingo"] = b_lstsq(series("tiingo"), ev, media, desv)
    # Alpaca con las acciones corporativas de Tiingo (cubre el dividendo que falta en Alpaca)
    out["lstsq_alpaca_precios_acciones_tiingo"] = b_lstsq(series("alpaca", "tiingo"), ev, media, desv)
    out["fecha"] = dt.datetime.now(dt.timezone.utc).isoformat()
    (RES / "cuadres_b.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return out


if __name__ == "__main__":
    que = sys.argv[1] if len(sys.argv) > 1 else "datos"
    r = cuadre_datos() if que == "datos" else cuadre_b()
    print(json.dumps(r, indent=1, ensure_ascii=True, default=str)[:6000])
