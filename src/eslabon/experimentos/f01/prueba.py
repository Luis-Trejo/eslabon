"""Prueba primaria de F01 (pre-registro `docs/hipotesis/pre-registros/F01-tsmc-sorpresa-mensual.md` + enmienda 1 +
D-027). Se corre UNA vez. No ajusta nada con base en resultados.

Uso:
    $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe -m eslabon.experimentos.f01.prueba

Entradas:
- `data/f01/eventos.csv` (111 eventos válidos; 54 entrenamiento 2016-2021, 57 validación 2022-01..2026-09).
- `data/f01/precios/barras.csv` y `acciones.csv`: copia local de `eslabon.barras_diarias` y
  `eslabon.acciones_corporativas` (Athena, perfil default, solo SELECT) para SOXX, SPY y SMH, fuentes alpaca y tiingo.
  Si no existen, se descargan con `descargar_precios()`.

Método (todo del pre-registro; lo que el pre-registro no fija se declara aquí ANTES de correr):
- Rendimiento total: índice que reinvierte dividendos en la fecha ex y aplica el factor de split en la fecha ex
  (cierres crudos de silver). Fuente primaria Alpaca (precios y acciones corporativas); Tiingo es verificación.
- Y = R(SOXX) - R(SPY) del cierre de t0-1 al cierre de t0+20; C = mismo diferencial de t0-22 a t0-1.
- S_std = (S - media_entrenamiento) / desviación_entrenamiento (desviación muestral, ddof=1, igual que
  `eventos.py`).
- Y = a + b*S_std + c*C + e por MCO; HAC Newey-West (Bartlett, 1 rezago, corrección n/(n-k)); p unilateral de b>0
  con t de Student de n-3 grados de libertad (también se reporta con normal).
- Bootstrap de bloques móviles de 3 eventos, B = 10,000, semilla SEMILLA; p_boot = fracción de b* <= 0.
- Placebo: ver DESPLAZAMIENTOS abajo. p95 con `np.percentile` (interpolación lineal, por defecto de numpy).
- Eventos sin precio suficiente para su ventana (p. ej. 2026-09: t0 = 2026-10-08, t0+20 aún no existe) se excluyen
  y se reportan.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from eslabon.experimentos.f01.estadistica import bootstrap_bloques, ols_hac

RAIZ = Path(__file__).resolve().parents[4]
DATA = RAIZ / "data" / "f01"
PRECIOS = DATA / "precios"
RESULTADOS = DATA / "resultados"
REGISTRO_LOCAL = DATA / "registro_intentos.jsonl"

FAMILIA = "F01"
SEMILLA = 20261023
B_BOOTSTRAP = 10_000
BLOQUE = 3
REZAGOS_HAC = 1
HORIZONTE = 21  # sesiones t0..t0+20
HORIZONTE_SENS = 5  # sesiones t0..t0+4 (sensibilidad 2)
VENTANA_C = 21  # cierre t0-22 -> cierre t0-1
FIN_ENTRENAMIENTO = "2021-12"
INICIO_VALIDACION = "2022-01"
FIN_VALIDACION = "2026-09"

# --- Placebo, declarado ANTES de correr (2026-10-23) ---------------------------------------------------------------
# Pre-registro: 20 fechas falsas con desplazamientos de ±10 a ±40 sesiones "sin traslape con ventanas reales".
# El traslape literal de ventanas de rendimiento es imposible de evitar: los eventos son mensuales (cada ~21
# sesiones) y cada ventana mide 21 sesiones, así que las ventanas reales cubren casi todas las sesiones. Se
# operacionaliza así (usando SOLO el calendario de t0, sin ver rendimientos):
#   1. Candidatos: d en ±10..±40 tales que, de los 111 t0 reales, a lo más 1 evento desplazado cae a ≤ 2 sesiones de
#      algún t0 real (la fecha falsa no es un anuncio real ni su vecino). Resultan ±10..±15 y ±29..±36 (28 valores).
#   2. Se eligen 20 con np.random.default_rng(SEMILLA).choice(candidatos, 20, replace=False).
#   3. En cada placebo se descarta el evento cuya fecha falsa quede a ≤ 2 sesiones de un t0 real, y los que no
#      tengan precios para su ventana.
# La regresión placebo usa el tramo de validación (el b real que se compara es el de validación), con S_std real y
# Y, C medidos en la fecha falsa.
CANDIDATOS_PLACEBO = [d for m in list(range(10, 16)) + list(range(29, 37)) for d in (m, -m)]
DESPLAZAMIENTOS = [-36, -34, -33, -32, -30, -29, -15, -13, -12, -11, 12, 14, 15, 29, 31, 32, 33, 34, 35, 36]
DISTANCIA_MIN_PLACEBO = 2

AWS = ["aws", "--profile", "default", "--region", "us-east-1"]


# --- Datos -----------------------------------------------------------------------------------------------------------

def _athena(sql: str) -> list[dict]:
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


def descargar_precios() -> None:
    PRECIOS.mkdir(parents=True, exist_ok=True)
    consultas = {
        "barras.csv": "SELECT fuente, ticker, fecha, cierre FROM eslabon.barras_diarias WHERE ticker IN "
                      "('SOXX','SPY','SMH') AND anio >= 2016 ORDER BY fuente, ticker, fecha",
        "acciones.csv": "SELECT fuente, ticker, fecha_ex, tipo, factor_split, dividendo, fecha_pago, "
                        "fecha_ex_es_sesion FROM eslabon.acciones_corporativas WHERE ticker IN ('SOXX','SPY','SMH') "
                        "AND anio >= 2016 ORDER BY fuente, ticker, fecha_ex",
    }
    for nombre, sql in consultas.items():
        filas = _athena(sql)
        with open(PRECIOS / nombre, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
            w.writeheader()
            w.writerows(filas)


def cargar_precios() -> tuple[pd.DataFrame, pd.DataFrame]:
    if not (PRECIOS / "barras.csv").exists() or not (PRECIOS / "acciones.csv").exists():
        descargar_precios()
    barras = pd.read_csv(PRECIOS / "barras.csv", parse_dates=["fecha"])
    acciones = pd.read_csv(PRECIOS / "acciones.csv", parse_dates=["fecha_ex"])
    return barras, acciones


def indice_total(cierres: pd.Series, acciones: pd.DataFrame) -> pd.Series:
    """Índice de rendimiento total (base 1) a partir de cierres crudos y acciones corporativas del mismo ticker.

    En la fecha ex t: R_t = f_t * (P_t + D_t) / P_{t-1}, con f_t = acciones nuevas por cada vieja (1 sin split) y
    D_t el dividendo por acción. Si la fecha ex no es sesión, se aplica en la siguiente sesión."""
    cierres = cierres.sort_index()
    fechas = cierres.index
    f = pd.Series(1.0, index=fechas)
    d = pd.Series(0.0, index=fechas)
    for _, a in acciones.iterrows():
        pos = fechas.searchsorted(a["fecha_ex"])
        if pos >= len(fechas) or pos == 0:
            continue  # fuera del rango de precios (antes del primer cierre no afecta rendimientos)
        t = fechas[pos]
        f[t] *= float(a["factor_split"]) if pd.notna(a["factor_split"]) else 1.0
        d[t] += float(a["dividendo"]) if pd.notna(a["dividendo"]) else 0.0
    bruto = f * (cierres + d) / cierres.shift(1)
    bruto.iloc[0] = 1.0
    return bruto.cumprod()


def indices_totales(barras: pd.DataFrame, acciones: pd.DataFrame, fuente: str,
                    acciones_fuente: str | None = None) -> pd.DataFrame:
    """DataFrame fecha x ticker con el índice de rendimiento total; solo fechas con cierre en todos los tickers."""
    acciones_fuente = acciones_fuente or fuente
    b = barras[barras.fuente == fuente].pivot(index="fecha", columns="ticker", values="cierre").dropna()
    a = acciones[acciones.fuente == acciones_fuente]
    return pd.DataFrame({t: indice_total(b[t], a[a.ticker == t]) for t in b.columns})


def cargar_eventos() -> pd.DataFrame:
    e = pd.read_csv(DATA / "eventos.csv")
    e = e[~e["excluido"].astype(bool)].copy()
    e["t0"] = pd.to_datetime(e["t0"])
    e["tramo"] = np.where(e["periodo"] <= FIN_ENTRENAMIENTO, "entrenamiento", "validacion")
    e = e[e["periodo"] <= FIN_VALIDACION].sort_values("t0").reset_index(drop=True)
    return e


# --- Variables -------------------------------------------------------------------------------------------------------

def diferencial(tr: pd.DataFrame, etf: str, i_ini: int, i_fin: int) -> float | None:
    """R(etf) - R(SPY) del cierre en la posición i_ini al cierre en i_fin (posiciones en el índice de sesiones)."""
    if i_ini < 0 or i_fin >= len(tr) or i_fin <= i_ini:
        return None
    a, b = tr.iloc[i_ini], tr.iloc[i_fin]
    return float(b[etf] / a[etf] - b["SPY"] / a["SPY"])


def variables(eventos: pd.DataFrame, tr: pd.DataFrame, etf: str = "SOXX", horizonte: int = HORIZONTE,
              desplazamiento: int = 0) -> pd.DataFrame:
    """Y y C por evento. `desplazamiento` corre t0 ese número de sesiones (placebo)."""
    pos = tr.index.get_indexer(eventos["t0"])
    if (pos < 0).any():
        faltan = eventos.loc[pos < 0, "t0"].dt.date.tolist()
        raise ValueError(f"t0 sin sesión en los precios: {faltan}")
    filas = []
    for p in pos:
        q = p + desplazamiento
        filas.append({"pos_t0": int(q),
                      "Y": diferencial(tr, etf, q - 1, q + horizonte - 1),
                      "C": diferencial(tr, etf, q - 1 - VENTANA_C, q - 1)})
    return pd.DataFrame(filas, index=eventos.index)


def estandarizacion(eventos: pd.DataFrame) -> tuple[float, float]:
    s = eventos.loc[eventos["tramo"] == "entrenamiento", "S"].astype(float)
    return float(s.mean()), float(s.std(ddof=1))


@dataclass
class Regresion:
    n: int
    a: float
    b: float
    c: float
    se_b: float
    t_b: float
    p_b: float
    p_b_normal: float
    se_c: float

    def a_dict(self) -> dict:
        return dict(self.__dict__)


def regresion(df: pd.DataFrame) -> Regresion:
    d = df.dropna(subset=["Y", "C", "S_std"])
    X = np.column_stack([np.ones(len(d)), d["S_std"].to_numpy(), d["C"].to_numpy()])
    r = ols_hac(d["Y"].to_numpy(), X, rezagos=REZAGOS_HAC)
    return Regresion(n=r.n, a=float(r.coef[0]), b=float(r.coef[1]), c=float(r.coef[2]), se_b=float(r.se[1]),
                     t_b=float(r.t[1]), p_b=float(r.p_unilateral_mayor(1)),
                     p_b_normal=float(r.p_unilateral_mayor_normal(1)), se_c=float(r.se[2]))


def armar(eventos: pd.DataFrame, tr: pd.DataFrame, media: float, desv: float, **kw) -> pd.DataFrame:
    v = variables(eventos, tr, **kw)
    out = eventos[["periodo", "t0", "tramo", "S"]].copy()
    out["S_std"] = (out["S"].astype(float) - media) / desv
    return out.join(v)


def placebo(eventos: pd.DataFrame, tr: pd.DataFrame, media: float, desv: float) -> list[dict]:
    pos_reales = tr.index.get_indexer(eventos["t0"])
    val = eventos["tramo"] == "validacion"
    salida = []
    for d in DESPLAZAMIENTOS:
        df = armar(eventos, tr, media, desv, desplazamiento=d)
        cerca = np.array([np.min(np.abs(pos_reales - q)) <= DISTANCIA_MIN_PLACEBO for q in df["pos_t0"]])
        sub = df[val & ~cerca]
        r = regresion(sub)
        salida.append({"desplazamiento": d, "n": r.n, "b": r.b, "descartados_cerca_de_t0_real": int((val & cerca).sum()),
                       "descartados_sin_precio": int(val.sum() - (val & cerca).sum() - r.n)})
    return salida


def bootstrap(df: pd.DataFrame, rng: np.random.Generator) -> dict:
    d = df.dropna(subset=["Y", "C", "S_std"])
    X = np.column_stack([np.ones(len(d)), d["S_std"].to_numpy(), d["C"].to_numpy()])
    bs = bootstrap_bloques(d["Y"].to_numpy(), X, BLOQUE, B_BOOTSTRAP, rng)
    return {"B": B_BOOTSTRAP, "bloque": BLOQUE, "p_boot_b_menor_igual_0": float(np.mean(bs <= 0)),
            "ic90": [float(np.percentile(bs, 5)), float(np.percentile(bs, 95))],
            "se_boot": float(np.std(bs, ddof=1))}


# --- Corrida ---------------------------------------------------------------------------------------------------------

def correr(registrar: bool = True) -> dict:
    assert sorted(np.random.default_rng(SEMILLA).choice(CANDIDATOS_PLACEBO, 20, replace=False).tolist()) == \
        DESPLAZAMIENTOS, "la lista de desplazamientos no corresponde a la semilla declarada"
    barras, acciones = cargar_precios()
    eventos = cargar_eventos()
    tr = indices_totales(barras, acciones, "alpaca")
    media, desv = estandarizacion(eventos)
    rng = np.random.default_rng(SEMILLA)

    prim = armar(eventos, tr, media, desv)
    tramos = {t: prim[prim["tramo"] == t] for t in ("entrenamiento", "validacion")}
    reg = {t: regresion(df) for t, df in tramos.items()}
    boot = bootstrap(tramos["validacion"], rng)
    plac = placebo(eventos, tr, media, desv)
    b_plac = np.array([p["b"] for p in plac])
    p95 = float(np.percentile(b_plac, 95))

    criterios = {
        "1_validacion_b_pos_p_menor_0.05": bool(reg["validacion"].b > 0 and reg["validacion"].p_b < 0.05),
        "2_b_real_mayor_p95_placebo": bool(reg["validacion"].b > p95),
        "3_mismo_signo_entrenamiento_validacion": bool(np.sign(reg["validacion"].b) == np.sign(reg["entrenamiento"].b)),
    }
    pasa = all(criterios.values())

    # Sensibilidades (solo reporte)
    sens = {}
    c_neg = prim[prim["C"] < 0]
    sens["1_C_negativo"] = {t: regresion(c_neg[c_neg["tramo"] == t]).a_dict() for t in tramos}
    h5 = armar(eventos, tr, media, desv, horizonte=HORIZONTE_SENS)
    sens["2_horizonte_5"] = {t: regresion(h5[h5["tramo"] == t]).a_dict() for t in tramos}
    smh = armar(eventos, tr, media, desv, etf="SMH")
    sens["3_SMH"] = {t: regresion(smh[smh["tramo"] == t]).a_dict() for t in tramos}

    sin_y = prim[prim["Y"].isna()]
    resultado = {
        "fecha_corrida": dt.datetime.now(dt.timezone.utc).isoformat(),
        "semilla": SEMILLA,
        "desplazamientos_placebo": DESPLAZAMIENTOS,
        "estandarizacion": {"media": media, "desviacion": desv},
        "eventos": {"validos": int(len(eventos)),
                    "por_tramo": prim.groupby("tramo").size().to_dict(),
                    "sin_Y_por_falta_de_precio": sin_y[["periodo"]].assign(t0=sin_y["t0"].dt.date.astype(str))
                    .to_dict("records")},
        "precios": {"fuente": "alpaca (precios y acciones corporativas)",
                    "primera_sesion": str(tr.index[0].date()), "ultima_sesion": str(tr.index[-1].date())},
        "primaria": {t: r.a_dict() for t, r in reg.items()},
        "bootstrap_validacion": boot,
        "placebo": {"corridas": plac, "p95": p95, "b_real_validacion": reg["validacion"].b,
                    "fraccion_placebos_mayores_o_iguales": float(np.mean(b_plac >= reg["validacion"].b))},
        "criterios": criterios,
        "pasa": pasa,
        "sensibilidades": sens,
        "estrategia": "no se corre: la prueba primaria no pasa" if not pasa else "pendiente (§7)",
    }
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    (RESULTADOS / "prueba.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False, default=str),
                                            encoding="utf-8")
    prim.assign(t0=prim["t0"].dt.date.astype(str)).to_csv(RESULTADOS / "eventos_con_rendimientos.csv", index=False)
    if registrar:
        registrar_intentos(resultado)
    return resultado


def registrar_intentos(res: dict) -> None:
    """Las 4 variantes de la familia en el registro local (los subagentes no escriben en registry/ de bronze)."""
    from eslabon.validacion.registro import RegistroIntentos

    reg = RegistroIntentos(REGISTRO_LOCAL)
    hip = "Sorpresa de ingreso mensual de TSMC vs guía -> SOXX-SPY 21 sesiones (pre-registro F01 + enmienda 1, D-027)"
    datos = {"silver": ["barras_diarias", "acciones_corporativas"], "fuente": "alpaca",
             "inicio": res["precios"]["primera_sesion"], "fin": res["precios"]["ultima_sesion"],
             "eventos": "data/f01/eventos.csv"}
    base = {"modelo": "Y=a+b*S_std+c*C", "hac_rezagos": REZAGOS_HAC, "S_std_media": res["estandarizacion"]["media"],
            "S_std_desv": res["estandarizacion"]["desviacion"]}
    variantes = {
        "primaria": ({**base, "etf": "SOXX", "horizonte": HORIZONTE, "filtro": None}, res["primaria"]),
        "sens1_C_negativo": ({**base, "etf": "SOXX", "horizonte": HORIZONTE, "filtro": "C<0"},
                             res["sensibilidades"]["1_C_negativo"]),
        "sens2_horizonte_5": ({**base, "etf": "SOXX", "horizonte": HORIZONTE_SENS, "filtro": None},
                              res["sensibilidades"]["2_horizonte_5"]),
        "sens3_SMH": ({**base, "etf": "SMH", "horizonte": HORIZONTE, "filtro": None}, res["sensibilidades"]["3_SMH"]),
    }
    for nombre, (conf, r) in variantes.items():
        metricas = {"b_validacion": r["validacion"]["b"], "p_validacion": r["validacion"]["p_b"],
                    "n_validacion": r["validacion"]["n"], "b_entrenamiento": r["entrenamiento"]["b"],
                    "n_entrenamiento": r["entrenamiento"]["n"]}
        if nombre == "primaria":
            metricas.update({"placebo_p95": res["placebo"]["p95"], "pasa": res["pasa"]})
        reg.registrar(FAMILIA, {"variante": nombre, **conf}, metricas, hipotesis=hip, datos=datos, semilla=SEMILLA,
                      notas="corrida única de la prueba primaria F01")


if __name__ == "__main__":
    r = correr()
    v, e = r["primaria"]["validacion"], r["primaria"]["entrenamiento"]
    print(f"validacion: n={v['n']} b={v['b']:.5f} se={v['se_b']:.5f} p={v['p_b']:.4f}")
    print(f"entrenamiento: n={e['n']} b={e['b']:.5f} se={e['se_b']:.5f} p={e['p_b']:.4f}")
    print(f"placebo p95={r['placebo']['p95']:.5f}  criterios={r['criterios']}  PASA={r['pasa']}")
