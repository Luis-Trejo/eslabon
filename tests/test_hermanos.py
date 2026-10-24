"""Detector "entre hermanos" (scripts/cuadres/hermanos.py) con datos sintéticos: sin Athena ni AWS."""

from __future__ import annotations

import datetime as dt
import importlib.util
import math
import random
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("cuadre_hermanos", RAIZ / "scripts" / "cuadres" / "hermanos.py")
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)

INICIO = dt.date(2005, 1, 3)
N = 600


def fechas(n=N):
    return [INICIO + dt.timedelta(days=i) for i in range(n)]


def mercado(semilla=7, n=N, choques=None):
    """Tres series de rendimientos log: OBJ = 1.0*m + ruido, H1 = 0.9*m + ruido, H2 = 1.1*m + ruido.
    `choques`: {(ticker, i): rendimiento extra en el día i}."""
    rnd = random.Random(semilla)
    choques = choques or {}
    rend = {"OBJ": [], "H1": [], "H2": []}
    for i in range(n):
        m = rnd.gauss(0, 0.01)
        for t, b in (("OBJ", 1.0), ("H1", 0.9), ("H2", 1.1)):
            rend[t].append(b * m + rnd.gauss(0, 0.002) + choques.get((t, i), 0.0))
    return rend


def a_logp(rend):
    fs = fechas(len(next(iter(rend.values()))) + 1)
    salida = {}
    for t, r in rend.items():
        acum, s = {fs[0]: 0.0}, 0.0
        for i, x in enumerate(r):
            s += x
            acum[fs[i + 1]] = s
        salida[t] = acum
    return salida


def cierre_malo(rend, t, i, tam):
    """Cierre del día i multiplicado por (1+tam): sube el rendimiento de i y baja el de i+1 lo mismo."""
    rend[t][i] += math.log(1 + tam)
    rend[t][i + 1] -= math.log(1 + tam)


def correr(rend, umbral=h.UMBRAL_Z):
    filas = h.detectar("OBJ", ["H1", "H2"], a_logp(rend))
    return filas, h.marcar(filas, umbral)


def test_cierre_malo_plantado_se_marca_como_ida_y_vuelta_y_se_clasifica():
    rend = mercado()
    cierre_malo(rend, "OBJ", 400, 0.08)
    filas, marcadas = correr(rend)
    dias = {str(m["fecha"]): m for m in marcadas}
    d_malo, d_vuelta = str(fechas(N + 1)[401]), str(fechas(N + 1)[402])
    assert d_malo in dias and dias[d_malo]["ida_y_vuelta"]
    assert d_vuelta in dias and str(dias[d_vuelta]["vuelta_de"]) == d_malo
    evs = {e["fecha"]: e for e in h.eventos(marcadas, {}, {})}
    assert evs[d_malo]["clase"] == "CIERRE_MALO_PROBABLE"
    assert evs[d_vuelta]["clase"] == "CIERRE_MALO_PROBABLE" and evs[d_vuelta]["barra_sospechosa"] == d_malo
    # fuera de esos dos días no hay marcas (ruido gaussiano con |z| > 6 es prácticamente imposible)
    assert set(dias) == {d_malo, d_vuelta}


def test_evento_de_mercado_comun_no_se_marca_como_cierre_malo():
    choques = {(t, 450): -0.10 * b for t, b in (("OBJ", 1.0), ("H1", 0.9), ("H2", 1.1))}
    choques |= {(t, 451): 0.06 * b for t, b in (("OBJ", 1.0), ("H1", 0.9), ("H2", 1.1))}
    filas, marcadas = correr(mercado(choques=choques))
    assert not marcadas  # los hermanos lo explican: residuo chico aunque el rendimiento sea de -10 %
    dia = next(f for f in filas if f["fecha"] == fechas(N + 1)[451])
    assert abs(dia["z"]) < 3 and dia["r"] < -0.08
    assert h.es_evento_de_mercado(dia)  # todos los hermanos con |z propio| >= 3 en la misma dirección


def test_evento_marcado_con_hermanos_que_se_movieron_se_clasifica_evento():
    """Si el objetivo se mueve MUCHO más que sus hermanos pero todos se movieron fuerte, es evento, no cierre malo."""
    marca = {"ticker": "OBJ", "fecha": INICIO, "fecha_previa": INICIO, "r": -0.12, "z": -7.0, "residuo": -0.05,
             "r2_max": 0.8, "arranque": False, "ida_y_vuelta": True, "vuelta_de": None,
             "hermanos": {"H1": {"r": -0.07, "z_propio": -6.0}, "H2": {"r": -0.08, "z_propio": -5.5}}}
    assert h.clasificar(marca, {}) == "EVENTO_DE_MERCADO"


def test_cierre_malo_de_un_hermano_no_marca_al_objetivo():
    rend = mercado()
    cierre_malo(rend, "H1", 400, 0.15)
    _, marcadas = correr(rend)
    assert not marcadas  # se toma el menor |z| de los 2 mejores hermanos: H2 sigue explicando al objetivo


def test_sin_look_ahead_cambiar_el_futuro_no_cambia_el_z_de_hoy():
    base = mercado()
    otro = mercado()
    for i in range(500, N):  # futuro distinto desde el día 500
        otro["OBJ"][i] += 0.05 * (-1) ** i
    f1, _ = correr(base)
    f2, _ = correr(otro)
    for a, b in zip(f1[:500], f2[:500]):
        if not a["arranque"]:
            assert a["z"] == b["z"]
    assert any(a["z"] != b["z"] for a, b in zip(f1[500:], f2[500:]))


def test_arranque_usa_los_primeros_rendimientos_y_lo_dice():
    rend = mercado()
    cierre_malo(rend, "OBJ", 5, 0.10)  # en los primeros días no hay 60 rendimientos previos
    filas, marcadas = correr(rend)
    assert filas[5]["arranque"] and not filas[200]["arranque"]
    assert any(m["fecha"] == fechas(N + 1)[6] and m["ida_y_vuelta"] for m in marcadas)


def test_z_nan_sin_estimacion_no_marca():
    rend = {t: r[:30] for t, r in mercado().items()}  # menos de MINIMO_OBS rendimientos en toda la serie
    filas, marcadas = correr(rend)
    assert filas and all(math.isnan(f["z"]) for f in filas)
    assert marcadas == []


def test_series_log_aplica_splits_dudosas_y_dividendos():
    d = [dt.date(2010, 1, i) for i in (4, 5, 6, 7, 8)]
    barras = [{"ticker": "X", "fecha": str(f), "cierre": c} for f, c in zip(d, (100.0, 50.0, 51.0, 999.0, 52.0))]
    splits = {"X": {d[1]: 2.0}}  # split 2:1 el día 5: el cierre de 50 equivale a 100
    dudosas = {("X", d[3])}
    divs = {"X": {d[2]: 0.5}}  # dividendo de 0.5 con ex el día 6
    lp = h.series_log(barras, splits, dudosas, divs)["X"]
    assert lp[d[1]] == pytest.approx(0.0)
    assert lp[d[2]] - lp[d[1]] == pytest.approx(math.log((51.0 + 0.5) / 50.0))
    assert d[3] not in lp and lp[d[4]] - lp[d[2]] == pytest.approx(math.log(52.0 / 51.0))


def test_dividendos_por_ticker_omite_los_reclasificados_como_split():
    filas = [{"fuente": "tiingo", "ticker": "GOOGL", "fecha_ex": "2014-04-03", "dividendo": "567.97"},
             {"fuente": "tiingo", "ticker": "XLF", "fecha_ex": "2016-09-19", "dividendo": "4.44"},
             {"fuente": "alpaca", "ticker": "XLF", "fecha_ex": "2016-09-19", "dividendo": "0.14"}]
    corr = [{"tipo": "split_faltante", "ticker": "GOOGL", "fecha": "2014-04-03", "factor_split": 2.0,
             "fuente_afectada": "tiingo", "reclasifica": {"fuente": "tiingo", "fecha_ex": "2014-04-03"}}]
    d = h.dividendos_por_ticker(filas, "tiingo", corr)
    assert d == {"XLF": {dt.date(2016, 9, 19): 4.44}}


def test_series_macro_tasas_invertidas_e_indices_en_log():
    m = h.series_macro([{"serie": "DGS10", "fecha": "2010-01-04", "valor": "3.85"},
                        {"serie": "DTWEXBGS", "fecha": "2010-01-04", "valor": "100"}])
    assert m["FRED:DGS10"][dt.date(2010, 1, 4)] == pytest.approx(-0.0385)
    assert m["FRED:DTWEXBGS"][dt.date(2010, 1, 4)] == pytest.approx(math.log(100))


def test_indicadores_de_barra():
    plana = {"fecha": "2001-10-02", "apertura": 13, "maximo": 13, "minimo": 13, "cierre": 13, "volumen": 1552800}
    assert h.indicadores_barra(plana, 2_000_000)["barra_plana"]
    assert not h.indicadores_barra(dict(plana, volumen=35), 2_000_000)["barra_plana"]  # casi sin operaciones
    fuera = {"fecha": "2010-05-06", "apertura": 20, "maximo": 21, "minimo": 19, "cierre": 22, "volumen": 10}
    assert h.indicadores_barra(fuera, 10)["cierre_fuera_rango"]
    redondo = {"fecha": "2000-01-07", "apertura": 165.9, "maximo": 180.0, "minimo": 165.0, "cierre": 180.0,
               "volumen": 1}
    ind = h.indicadores_barra(redondo, 100)
    assert ind["cierre_extremo_redondo"] and ind["volumen_anomalo"]
    assert h.clasificar({"hermanos": {}, "r": 0.1, "residuo": 0.1}, ind) == "CIERRE_MALO_PROBABLE"


def test_calibrar_precision_y_recall_contra_otra_fuente():
    rend = mercado()
    cierre_malo(rend, "OBJ", 400, 0.08)
    filas, marcadas = correr(rend)
    limpio = a_logp(mercado())  # "Alpaca": la misma serie sin el cierre malo
    r = h.calibrar(marcadas, limpio, filas)
    assert r["discrepancias_reales"] == 2 and r["marcas"] == 2
    assert r["precision"] == 1.0 and r["recall"] == 1.0 and r["precision_ida_y_vuelta"] == 1.0
    assert r["recall_por_tamano"][">5%"] == {"discrepancias": 2, "marcadas": 2}


def test_plantar_es_reproducible_y_respeta_el_corte():
    barras = [{"ticker": "X", "fecha": str(f), "cierre": 100.0} for f in fechas(400)]
    c1, p1 = h.plantar(barras, 5, 0.1, semilla=1, desde="2005-03-01")
    c2, p2 = h.plantar(barras, 5, 0.1, semilla=1, desde="2005-03-01")
    assert p1 == p2 and len(p1) == 5 and all(str(f) >= "2005-03-01" for _, f in p1)
    cambiados = [b for b in c1 if b["cierre"] != 100.0]
    assert len(cambiados) == 5 and all(b["cierre"] in (90.0, 110.00000000000001, 110.0) for b in cambiados)
    assert barras[0]["cierre"] == 100.0  # no muta la entrada


def test_grupos_cubren_los_etf_de_referencia_del_universo():
    import json

    uni = json.loads((RAIZ / "config" / "universo_etapa1.json").read_text(encoding="utf-8"))
    refs = {e["ticker"] for e in uni["grupos"]["etf_referencia"]}
    assert set(h.GRUPOS) == refs and len(refs) == 41
    for t, hs in h.GRUPOS.items():
        assert t not in hs and len(hs) >= 3
        assert all(x in refs or x.startswith("FRED:") for x in hs)
