"""Pruebas unitarias del gestor de riesgo: un control a la vez, con motivo legible."""

from __future__ import annotations

import json
from datetime import date, datetime, time

import numpy as np
import pandas as pd
import pytest

from eslabon.riesgo import (
    APROBADA,
    RECHAZADA,
    RECORTADA,
    ContextoMercado,
    EstadoCuenta,
    EstadoInterruptores,
    Instrumento,
    ParametrosRiesgo,
    antiguedad_en_sesiones,
    evaluar,
    kill_switch_activo,
    senal_burbuja,
)

SESIONES = tuple(date(2026, 10, d) for d in (19, 20, 21, 22, 23))
HOY = datetime(2026, 10, 22, 10, 0)
IA = "cadena_ia"

CATALOGO = {
    "SPY": Instrumento("SPY", tipo="etf", admite_fraccion=True),
    "QQQ": Instrumento("QQQ", tipo="etf", admite_fraccion=True),
    "SMH": Instrumento("SMH", tipo="etf", temas=IA, admite_fraccion=True),
    "SOXX": Instrumento("SOXX", tipo="etf", temas=IA, admite_fraccion=True),
    "NVDA": Instrumento("NVDA", tipo="accion", capa="L02", temas=IA),
    "AMD": Instrumento("AMD", tipo="accion", capa="L02", temas=IA),
    "TSM": Instrumento("TSM", tipo="accion", capa="L04", temas=IA),
    "VRT": Instrumento("VRT", tipo="accion", capa="L09", temas=IA),
    "MU": Instrumento("MU", tipo="accion", capa="L03", temas=IA),
    "KOR": Instrumento("KOR", tipo="accion", capa="L03", temas=IA, lote=10),
    "SOXL": Instrumento("SOXL", tipo="etf_apalancado", temas=IA, admite_fraccion=True),
    "CHN": Instrumento("CHN", tipo="accion"),
}
PRECIOS = {"SPY": 700.0, "QQQ": 600.0, "SMH": 300.0, "SOXX": 250.0, "NVDA": 180.0, "AMD": 150.0, "TSM": 200.0,
           "VRT": 100.0, "MU": 120.0, "KOR": 10.0, "SOXL": 40.0, "CHN": 20.0}


def cov_simple(rho: float = 0.3, especiales: dict[tuple[str, str], float] | None = None) -> pd.DataFrame:
    simbolos = sorted(PRECIOS)
    n = len(simbolos)
    c = np.full((n, n), rho)
    np.fill_diagonal(c, 1.0)
    pos = {s: i for i, s in enumerate(simbolos)}
    for (a, b), r in (especiales or {}).items():
        c[pos[a], pos[b]] = c[pos[b], pos[a]] = r
    vol = np.full(n, 0.02)
    return pd.DataFrame(c * np.outer(vol, vol), index=simbolos, columns=simbolos)


def contexto(momento: datetime = HOY, ultima: date = date(2026, 10, 21), **kw) -> ContextoMercado:
    return ContextoMercado(momento_ejecucion=momento, sesiones=SESIONES,
                           ultima_fecha_dato={s: ultima for s in PRECIOS}, **kw)


def cuenta(efectivo: float = 100_000.0, posiciones: dict | None = None, **kw) -> EstadoCuenta:
    return EstadoCuenta(efectivo=efectivo, posiciones=posiciones or {}, precios=dict(PRECIOS), **kw)


def correr(pesos, cta=None, ctx=None, params=None, inter=None, cov="defecto"):
    return evaluar(
        pesos, cta or cuenta(), CATALOGO, ctx or contexto(), params or ParametrosRiesgo(),
        inter or EstadoInterruptores(), cov_simple() if isinstance(cov, str) else cov,
    )


def peso_tema(res, tema=IA):
    return sum(d.peso_final for s, d in res.decisiones.items() if tema in CATALOGO[s].temas)


# ------------------------------------------------------------------ aprobación, tamaño y redondeo

def test_aprobada_simple_con_fraccion():
    res = correr({"SPY": 0.15})
    d = res.decisiones["SPY"]
    assert res.operable and d.estado == APROBADA
    assert d.cantidad_final == pytest.approx(15_000 / 700, abs=1e-6)
    assert d.cantidad_final <= 15_000 / 700  # truncado, nunca hacia arriba


def test_tope_por_posicion_etf():
    d = correr({"SPY": 0.5}).decisiones["SPY"]
    assert d.estado == RECORTADA and d.peso_final == pytest.approx(0.20, abs=1e-6)
    assert any("tope por posición" in m for m in d.motivos)


def test_tope_por_posicion_accion():
    d = correr({"NVDA": 0.10}).decisiones["NVDA"]
    assert d.estado == RECORTADA and d.peso_final <= 0.05
    assert d.cantidad_final == 27  # floor(5000 / 180)


def test_acciones_enteras_redondea_hacia_abajo():
    cta = cuenta(efectivo=10_000)
    d = correr({"NVDA": 0.05}, cta=cta).decisiones["NVDA"]
    assert d.cantidad_final == 2  # 500 / 180 = 2.78
    assert d.estado == APROBADA and any("redondeo" in m for m in d.motivos)


def test_aumento_menor_a_una_accion_se_rechaza():
    cta = cuenta(efectivo=1_000)
    d = correr({"NVDA": 0.05}, cta=cta).decisiones["NVDA"]  # 50 USD < 1 acción de 180
    assert d.estado == RECHAZADA and d.cantidad_final == 0
    assert any("unidad completa" in m for m in d.motivos)


def test_respeta_lote():
    d = correr({"KOR": 0.05}, cta=cuenta(efectivo=10_000)).decisiones["KOR"]  # 500 / 10 = 50 -> lotes de 10
    assert d.cantidad_final == 50 and d.cantidad_final % 10 == 0
    d = correr({"KOR": 0.049}, cta=cuenta(efectivo=10_000)).decisiones["KOR"]  # 49 -> 40
    assert d.cantidad_final == 40


def test_valor_minimo_de_orden():
    params = ParametrosRiesgo(valor_minimo_orden=100)
    d = correr({"SPY": 0.0005}, params=params).decisiones["SPY"]  # 50 USD
    assert d.estado == RECHAZADA and d.cantidad_final == 0


# ------------------------------------------------------------------ entradas inválidas y listas

def test_sin_cortos():
    d = correr({"SPY": -0.3}).decisiones["SPY"]
    assert d.cantidad_final == 0 and any("cortos" in m for m in d.motivos)


def test_corto_sobre_posicion_existente_vende_todo():
    d = correr({"SPY": -0.3}, cta=cuenta(posiciones={"SPY": 10}, efectivo=93_000)).decisiones["SPY"]
    assert d.cantidad_final == 0 and d.estado == RECORTADA


def test_peso_nan_se_rechaza_y_congela():
    d = correr({"SPY": float("nan")}, cta=cuenta(posiciones={"SPY": 10}, efectivo=93_000)).decisiones["SPY"]
    assert d.estado == RECHAZADA and d.congelada and d.cantidad_final == 10


def test_fuera_de_catalogo():
    d = correr({"ZZZ": 0.1}).decisiones["ZZZ"]
    assert d.estado == RECHAZADA and "catálogo" in d.motivos[0]


def test_lista_ns_cmic_solo_permite_reducir():
    params = ParametrosRiesgo(listas_negras={"NS-CMIC": frozenset({"CHN"})})
    d = correr({"CHN": 0.05}, params=params).decisiones["CHN"]
    assert d.estado == RECHAZADA and any("NS-CMIC" in m for m in d.motivos)
    cta = cuenta(posiciones={"CHN": 200}, efectivo=96_000)  # 4 %
    d = correr({"CHN": 0.01}, cta=cta, params=params).decisiones["CHN"]
    assert d.estado == APROBADA and d.cantidad_final == 50


def test_lista_negra_y_lista_blanca():
    params = ParametrosRiesgo(lista_negra=frozenset({"AMD"}), lista_blanca=frozenset({"SPY", "AMD", "NVDA"}))
    res = correr({"AMD": 0.05, "QQQ": 0.1, "SPY": 0.1}, params=params)
    assert res.decisiones["AMD"].estado == RECHAZADA
    assert any("lista blanca" in m for m in res.decisiones["QQQ"].motivos)
    assert res.decisiones["SPY"].estado == APROBADA


def test_tipo_apalancado_prohibido():
    d = correr({"SOXL": 0.05}).decisiones["SOXL"]
    assert d.estado == RECHAZADA and any("etf_apalancado" in m for m in d.motivos)


# ------------------------------------------------------------------ controles globales

def test_kill_switch_no_opera():
    res = correr({"SPY": 0.1}, inter=EstadoInterruptores(kill_switch=True))
    assert not res.operable and res.ordenes() == {}
    assert any("kill switch" in m for m in res.motivos_globales)
    assert res.decisiones["SPY"].estado == RECHAZADA


def test_perdida_diaria():
    assert not correr({"SPY": 0.1}, cta=cuenta(pnl_dia=-2_000, capital_inicio_dia=100_000)).operable
    assert correr({"SPY": 0.1}, cta=cuenta(pnl_dia=-1_999, capital_inicio_dia=100_000)).operable


def test_drawdown():
    res = correr({"SPY": 0.1}, cta=cuenta(maximo_historico=111_200))  # -10.07 %
    assert not res.operable and "drawdown" in res.motivos_globales[0]
    assert correr({"SPY": 0.1}, cta=cuenta(maximo_historico=111_000)).operable  # -9.9 %


def test_perdida_total_del_experimento():
    res = correr({"SPY": 0.1}, cta=cuenta(capital_inicial_experimento=118_000))
    assert not res.operable and "experimento" in res.motivos_globales[0]


def test_calidad_y_dia_sin_sesion():
    assert not correr({"SPY": 0.1}, ctx=contexto(calidad_datos_ok=False)).operable
    res = correr({"SPY": 0.1}, ctx=contexto(momento=datetime(2026, 10, 24, 10, 0), ultima=date(2026, 10, 23)))
    assert not res.operable and "no es día de sesión" in res.motivos_globales[0]


def test_cuenta_invalida_detiene():
    cta = cuenta(posiciones={"ZZZ": 5})
    assert not correr({"SPY": 0.1}, cta=cta).operable
    cta = cuenta(posiciones={"SPY": -5})
    res = correr({"SPY": 0.1}, cta=cta)
    assert not res.operable and "corta" in res.motivos_globales[0]


def test_efectivo_negativo_se_corrige_con_exposicion_bruta():
    cta = cuenta(efectivo=-10_000, posiciones={"SPY": 200})  # 140k en SPY con capital 130k
    res = correr({"SPY": 1.0}, cta=cta, params=ParametrosRiesgo(tope_posicion_etf=1.0))
    assert res.alertas and res.decisiones["SPY"].peso_final <= 1.0


# ------------------------------------------------------------------ frescura y horario

def test_datos_viejos_congelan():
    d = correr({"SPY": 0.1}, ctx=contexto(ultima=date(2026, 10, 20))).decisiones["SPY"]
    assert d.estado == RECHAZADA and "datos viejos" in d.motivos[0]


def test_escenario_a_dato_de_ayer_y_orden_a_la_apertura():
    ctx = contexto(momento=datetime(2026, 10, 23, 9, 30), ultima=date(2026, 10, 22))
    assert correr({"SPY": 0.1}, ctx=ctx).decisiones["SPY"].estado == APROBADA


def test_antiguedad_en_sesiones():
    assert antiguedad_en_sesiones(date(2026, 10, 22), date(2026, 10, 22), SESIONES) == 0
    assert antiguedad_en_sesiones(date(2026, 10, 21), date(2026, 10, 22), SESIONES) == 1
    assert antiguedad_en_sesiones(date(2026, 10, 18), date(2026, 10, 20), SESIONES) == 2  # domingo -> martes


def test_fuera_de_horario_y_cierre_anticipado():
    d = correr({"SPY": 0.1}, ctx=contexto(momento=datetime(2026, 10, 22, 8, 0))).decisiones["SPY"]
    assert d.estado == RECHAZADA and "fuera de horario" in d.motivos[0]
    ctx = contexto(momento=datetime(2026, 10, 22, 14, 0), cierres_anticipados={date(2026, 10, 22): time(13, 0)})
    assert correr({"SPY": 0.1}, ctx=ctx).decisiones["SPY"].estado == RECHAZADA


# ------------------------------------------------------------------ concentración

def test_tope_por_capa():
    params = ParametrosRiesgo(tope_posicion_accion=0.20)
    res = correr({"NVDA": 0.2, "AMD": 0.2}, params=params)
    capa = res.decisiones["NVDA"].peso_final + res.decisiones["AMD"].peso_final
    assert capa <= 0.25 + 1e-9 and capa > 0.24
    assert any("capa L02" in m for m in res.decisiones["NVDA"].motivos)


def test_tope_por_tema_60():
    params = ParametrosRiesgo(tope_posicion_accion=0.25, tope_posicion_etf=0.25)
    res = correr({"NVDA": 0.2, "TSM": 0.2, "VRT": 0.2, "MU": 0.2, "SMH": 0.2}, params=params)
    assert peso_tema(res) <= 0.60 + 1e-9 and peso_tema(res) > 0.59


def test_interruptor_burbuja_baja_tema_a_30():
    params = ParametrosRiesgo(tope_posicion_accion=0.25, tope_posicion_etf=0.25)
    res = correr({"NVDA": 0.2, "TSM": 0.2, "VRT": 0.2, "SPY": 0.2}, params=params,
                 inter=EstadoInterruptores(burbuja_activa=True))
    assert peso_tema(res) <= 0.30 + 1e-9
    assert any("H-IA5" in m for m in res.decisiones["NVDA"].motivos)
    assert res.decisiones["SPY"].estado == APROBADA


def test_tema_recorta_primero_los_aumentos():
    params = ParametrosRiesgo(tope_posicion_accion=0.30)
    cta = cuenta(efectivo=80_000, posiciones={"NVDA": 20_000 / 180})  # NVDA ~20 %
    cta.posiciones["NVDA"] = 111  # 19,980
    cta.efectivo = 100_000 - 19_980
    res = correr({"NVDA": 0.1998, "TSM": 0.2, "VRT": 0.2}, cta=cta, params=params,
                 inter=EstadoInterruptores(burbuja_activa=True))
    assert res.decisiones["NVDA"].cantidad_final == 111  # no se toca lo que no aumenta
    assert peso_tema(res) <= 0.30 + 1e-9


def test_congeladas_que_exceden_el_tema_generan_alerta():
    params = ParametrosRiesgo(tope_posicion_accion=0.6)
    cta = cuenta(efectivo=50_000, posiciones={"VRT": 500})  # 50 % en VRT
    ctx = contexto()
    ctx.ultima_fecha_dato["VRT"] = date(2026, 10, 19)  # VRT con datos viejos -> congelada
    res = correr({"VRT": 0.5, "TSM": 0.05, "SPY": 0.1}, cta=cta, ctx=ctx, params=params,
                 inter=EstadoInterruptores(burbuja_activa=True))
    assert res.decisiones["VRT"].congelada and res.decisiones["TSM"].cantidad_final == 0
    assert any("congeladas" in a for a in res.alertas)
    assert res.decisiones["SPY"].estado == APROBADA


def test_exposicion_bruta():
    params = ParametrosRiesgo(tope_posicion_etf=0.6)
    res = correr({"SPY": 0.6, "QQQ": 0.6}, params=params)
    assert sum(d.peso_final for d in res.decisiones.values()) <= 1.0 + 1e-9


# ------------------------------------------------------------------ órdenes por día

def test_tope_de_ordenes_por_dia_prioriza_el_aumento_mayor():
    res = correr({"SPY": 0.10, "QQQ": 0.05}, cta=cuenta(ordenes_hoy=19))
    assert res.decisiones["SPY"].estado == APROBADA
    assert res.decisiones["QQQ"].estado == RECHAZADA
    assert "órdenes por día" in res.decisiones["QQQ"].motivos[0]


def test_reducciones_pasan_aunque_se_agote_el_tope():
    cta = cuenta(efectivo=93_000, posiciones={"SPY": 10}, ordenes_hoy=20)
    res = correr({"SPY": 0.0, "QQQ": 0.1}, cta=cta)
    assert res.decisiones["SPY"].cantidad_final == 0
    assert res.decisiones["QQQ"].estado == RECHAZADA


# ------------------------------------------------------------------ correlación

def test_pareja_muy_correlacionada():
    cov = cov_simple(especiales={("SPY", "QQQ"): 0.95})
    res = correr({"SPY": 0.2, "QQQ": 0.2}, cov=cov)
    total = res.decisiones["SPY"].peso_final + res.decisiones["QQQ"].peso_final
    assert total <= 0.30 + 1e-9 and any("pareja" in m for m in res.decisiones["SPY"].motivos)


def test_correlacion_del_portafolio_contra_smh():
    res = correr({"SMH": 0.2})  # el portafolio sería SMH puro: correlación 1
    d = res.decisiones["SMH"]
    assert d.estado == RECHAZADA and "correlación del portafolio" in d.motivos[0]
    res = correr({"SMH": 0.2, "SPY": 0.2, "QQQ": 0.2, "TSM": 0.05})  # diversificado: pasa
    assert res.decisiones["SMH"].estado == APROBADA


def test_correlacion_reduce_posiciones_existentes_si_no_basta():
    cta = cuenta(efectivo=80_000, posiciones={"SMH": 200 / 3})  # SMH ~20 %, sin aumentos posibles
    cta.posiciones["SMH"] = 66.0
    res = correr({"SMH": 0.198}, cta=cta)
    assert res.decisiones["SMH"].cantidad_final == 0
    assert res.decisiones["SMH"].estado == RECORTADA


def test_sin_matriz_de_covarianza():
    res = correr({"SPY": 0.1}, cov=None)
    assert res.decisiones["SPY"].estado == RECHAZADA and "covarianza" in res.decisiones["SPY"].motivos[0]
    res = correr({"SPY": 0.1}, cov=None, params=ParametrosRiesgo(exigir_matriz_correlacion=False))
    assert res.decisiones["SPY"].estado == APROBADA and res.alertas


def test_matriz_invalida_se_reporta():
    cov = cov_simple()
    cov.iloc[0, 1] = 5.0  # asimétrica
    res = correr({"SPY": 0.1}, cov=cov)
    assert "inválida" in res.decisiones["SPY"].motivos[0]


def test_instrumento_fuera_de_la_matriz():
    cov = cov_simple().drop(index="VRT", columns="VRT")
    assert correr({"VRT": 0.05}, cov=cov).decisiones["VRT"].estado == RECHAZADA


# ------------------------------------------------------------------ faltantes, determinismo, salida

def test_faltantes_como_cero_o_se_mantienen():
    cta = cuenta(efectivo=93_000, posiciones={"SPY": 10})
    assert correr({"QQQ": 0.1}, cta=cta).decisiones["SPY"].cantidad_final == 0
    res = correr({"QQQ": 0.1}, cta=cta, params=ParametrosRiesgo(faltantes_como_cero=False))
    assert res.decisiones["SPY"].cantidad_final == 10


def test_determinista_y_resumen():
    pesos = {"SPY": 0.3, "NVDA": 0.1, "SMH": 0.2, "SOXL": 0.1, "ZZZ": 0.1}
    a, b = correr(pesos), correr(pesos)
    assert a.ordenes() == b.ordenes()
    texto = a.resumen()
    assert "SPY" in texto and "recortada" in texto and "rechazada" in texto


# ------------------------------------------------------------------ parámetros e interruptores

def test_parametros_desde_dict_y_json(tmp_path):
    p = ParametrosRiesgo.desde_dict({"topes_tema": {"cadena_ia": 0.4}, "lista_negra": ["X"]})
    assert p.topes_tema_vigentes(False)["cadena_ia"] == 0.4
    assert p.topes_tema_vigentes(True)["cadena_ia"] == 0.3
    assert p.lista_negra == frozenset({"X"})
    ruta = tmp_path / "riesgo.json"
    ruta.write_text(json.dumps({"tope_capa": 0.2, "listas_negras": {"NS-CMIC": ["CHN"]}}), encoding="utf-8")
    p = ParametrosRiesgo.desde_archivo(ruta)
    assert p.tope_capa == 0.2 and "CHN" in p.listas_negras["NS-CMIC"]
    with pytest.raises(ValueError, match="desconocidos"):
        ParametrosRiesgo.desde_dict({"tope_inventado": 1})
    with pytest.raises(ValueError, match="fuera de"):
        ParametrosRiesgo(tope_capa=1.5)


def test_kill_switch_por_archivo_y_variable(tmp_path):
    assert kill_switch_activo(tmp_path, entorno={}) == (False, [])
    (tmp_path / "KILL").write_text("", encoding="utf-8")
    activo, motivos = kill_switch_activo(tmp_path, entorno={"RADAR_KILL": "1"})
    assert activo and len(motivos) == 2
    assert kill_switch_activo(None, entorno={}, bandera_externa=True)[0]


def test_senal_burbuja():
    fechas = pd.bdate_range("2022-01-03", periods=600)
    subida = pd.Series(np.linspace(100, 260, 600), index=fechas)
    plano = pd.Series(np.linspace(100, 150, 600), index=fechas)
    assert senal_burbuja(subida)
    assert not senal_burbuja(plano)
    assert not senal_burbuja(subida, precios_mercado=subida)  # neto de mercado = 0
    assert senal_burbuja(subida.iloc[:100])  # sin historia: conservador
