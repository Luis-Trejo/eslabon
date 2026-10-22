"""Propiedad central del gestor: ninguna salida viola ningún tope.

El verificador de este archivo se escribió aparte del gestor (no reutiliza su código) para que un bug compartido no se
esconda. Dos baterías: 10,000 casos de hypothesis (un paso, entradas hostiles) y 1,000 secuencias de 10 días con
choques simultáneos en todas las capas (10,000 evaluaciones más).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, time

import numpy as np
import pandas as pd
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st

from eslabon.riesgo import (
    APROBADA,
    ContextoMercado,
    EstadoCuenta,
    EstadoInterruptores,
    Instrumento,
    ParametrosRiesgo,
    evaluar,
)

SESIONES = tuple(pd.bdate_range("2026-10-01", "2026-10-30").date)
BENCH = "BM"
TEMAS = ("cadena_ia", "energia")
CAPAS = (None, "L01", "L02", "L03")
TOL = 1e-6


@dataclass
class Escenario:
    pesos: dict
    cuenta: EstadoCuenta
    catalogo: dict
    contexto: ContextoMercado
    params: ParametrosRiesgo
    inter: EstadoInterruptores
    cov: pd.DataFrame | None


# ----------------------------------------------------------------------------- verificador independiente

def _congelado_esperado(s: str, e: Escenario) -> bool:
    sol = e.pesos.get(s, 0.0)
    if s in e.pesos and not (isinstance(sol, (int, float)) and math.isfinite(sol)):
        return True
    inst = e.catalogo.get(s)
    if inst is None:
        return True
    precio = e.cuenta.precios.get(s)
    if precio is None or not math.isfinite(precio) or precio <= 0:
        return True
    ultima = e.contexto.ultima_fecha_dato.get(s)
    hoy = e.contexto.momento_ejecucion.date()
    if ultima is None or ultima > hoy:
        return True
    edad = sum(1 for x in e.contexto.sesiones if ultima < x <= hoy)
    if edad > e.params.max_sesiones_antiguedad:
        return True
    hora = e.contexto.momento_ejecucion.time()
    cierre = min(inst.cierre, e.contexto.cierres_anticipados.get(hoy, inst.cierre))
    return not (inst.apertura <= hora < cierre)


def _cov_util(e: Escenario) -> pd.DataFrame | None:
    c = e.cov
    if c is None or list(c.index) != list(c.columns):
        return None
    m = c.to_numpy(float)
    if not np.all(np.isfinite(m)) or not np.allclose(m, m.T, atol=1e-12, rtol=1e-9):
        return None
    if e.params.tope_correlacion_portafolio is not None and BENCH not in c.index:
        return None
    return c


def verificar(e: Escenario, res) -> list[str]:
    errores: list[str] = []
    p = e.params
    if not res.operable:
        if res.ordenes():
            errores.append("detenido pero con órdenes")
        return errores
    cap = e.cuenta.capital
    q = {s: d.cantidad_final for s, d in res.decisiones.items()}
    q0 = {s: d.cantidad_actual for s, d in res.decisiones.items()}
    precio = e.cuenta.precios
    w = {s: (q[s] * precio[s] / cap if q[s] != 0 else 0.0) for s in q}
    congelado = {s: _congelado_esperado(s, e) for s in q}
    for s, d in res.decisiones.items():
        if q[s] < 0:
            errores.append(f"{s} en corto")
        if congelado[s] and q[s] != q0[s]:
            errores.append(f"{s} debía quedar congelado y cambió")
        if d.estado != APROBADA and not d.motivos:
            errores.append(f"{s} {d.estado} sin motivo")
    libres = [s for s in q if not congelado[s]]

    def grupo(miembros, tope, nombre):
        if sum(w[s] for s in miembros) > tope + TOL and any(q[s] != 0 for s in miembros if not congelado[s]):
            errores.append(f"{nombre}: {sum(w[s] for s in miembros):.4f} > {tope:.4f}")

    grupo(list(q), p.exposicion_bruta_max, "exposición bruta")
    for s in libres:
        inst = e.catalogo[s]
        tope = p.tope_posicion_etf if inst.tipo == "etf" else p.tope_posicion_accion
        if w[s] > tope + TOL:
            errores.append(f"{s} excede tope por posición {w[s]:.4f} > {tope}")
        prohibido = (inst.tipo not in p.tipos_permitidos or s in p.lista_negra
                     or (p.lista_blanca is not None and s not in p.lista_blanca)
                     or any(s in lst for lst in p.listas_negras.values()))
        if prohibido and q[s] > q0[s]:
            errores.append(f"{s} prohibido y aumentó")
        if q[s] != q0[s] and not inst.admite_fraccion:
            u = q[s] / inst.lote
            if abs(u - round(u)) > 1e-9:
                errores.append(f"{s} no respeta lote")
        d = res.decisiones[s]
        sol = e.pesos.get(s, 0.0 if p.faltantes_como_cero else d.peso_actual)
        if d.estado == APROBADA and math.isfinite(sol):
            unidad = (10 ** -p.decimales_fraccion if inst.admite_fraccion else inst.lote) * precio[s] / cap
            objetivo = max(sol, 0.0)
            if not (objetivo - unidad - TOL <= w[s] <= objetivo + TOL):
                errores.append(f"{s} aprobada pero {w[s]:.6f} lejos de lo pedido {objetivo:.6f}")
    for capa in {i.capa for s, i in e.catalogo.items() if i.capa and s in q}:
        grupo([s for s in q if s in e.catalogo and e.catalogo[s].capa == capa],
              p.topes_capa_especificos.get(capa, p.tope_capa), f"capa {capa}")
    topes_tema = dict(p.topes_tema)
    if e.inter.burbuja_activa:
        for t, v in p.topes_tema_burbuja.items():
            topes_tema[t] = min(topes_tema.get(t, 1.0), v)
    for tema, tope in topes_tema.items():
        grupo([s for s in q if s in e.catalogo and tema in e.catalogo[s].temas], tope, f"tema {tema}")
    aumentos = [s for s in q if q[s] > q0[s]]
    if len(aumentos) > max(0, p.max_ordenes_dia - e.cuenta.ordenes_hoy):
        errores.append(f"{len(aumentos)} aumentos con capacidad {p.max_ordenes_dia - e.cuenta.ordenes_hoy}")
    cov = _cov_util(e)
    if p.exigir_matriz_correlacion:
        for s in aumentos:
            if cov is None or s not in cov.index:
                errores.append(f"{s} aumentó sin datos de correlación")
    if cov is not None:
        # Convención compartida con el gestor: varianza <= 1e-18 cuenta como 0 (correlación 0).
        var = pd.Series(np.diag(cov.to_numpy(float)), index=cov.index)
        en = [s for s in q if s in cov.index]
        for i, a in enumerate(en):
            for b in en[i + 1:]:
                if var[a] > 1e-18 and var[b] > 1e-18:
                    rho_ab = cov.loc[a, b] / (math.sqrt(var[a]) * math.sqrt(var[b]))
                    if rho_ab > p.umbral_correlacion_pareja:
                        grupo([a, b], p.tope_suma_pareja, f"pareja {a}-{b}")
        if p.tope_correlacion_portafolio is not None and en:
            wv = pd.Series({s: w[s] for s in en})
            sub = cov.loc[en, en]
            var_p = float(wv @ sub @ wv)
            var_b = float(var[BENCH])
            if var_p > 1e-18 and var_b > 1e-18:
                rho = float(wv @ cov.loc[en, BENCH]) / (math.sqrt(var_p) * math.sqrt(var_b))
                if rho > p.tope_correlacion_portafolio + TOL and any(q[s] != 0 for s in en if not congelado[s]):
                    errores.append(f"correlación del portafolio {rho:.4f} > {p.tope_correlacion_portafolio}")
    return errores


# ----------------------------------------------------------------------------- generador hypothesis

def _cov_factorial(simbolos, cargas, idio):
    b = np.array(cargas)
    m = b @ b.T + np.diag(np.array(idio) ** 2)
    return pd.DataFrame(m, index=simbolos, columns=simbolos)


@st.composite
def escenarios(draw) -> Escenario:
    n = draw(st.integers(2, 9))
    simbolos = [f"S{i}" for i in range(n)] + [BENCH]
    catalogo = {}
    for s in simbolos:
        catalogo[s] = Instrumento(
            s,
            tipo="etf" if s == BENCH else draw(st.sampled_from(["etf", "accion", "accion", "etf_apalancado"])),
            capa=None if s == BENCH else draw(st.sampled_from(CAPAS)),
            temas=frozenset({"cadena_ia"}) if s == BENCH else frozenset(
                draw(st.sets(st.sampled_from(TEMAS), max_size=2))),
            lote=draw(st.sampled_from([1.0, 1.0, 1.0, 5.0, 100.0])),
            admite_fraccion=draw(st.booleans()),
        )
    if draw(st.booleans()):
        catalogo.pop(simbolos[0])  # un instrumento fuera de catálogo
    precios = {s: draw(st.floats(0.5, 3000)) for s in simbolos}
    efectivo = draw(st.floats(500, 1_000_000))
    posiciones = {}
    for s in simbolos:
        if draw(st.integers(0, 2)) == 0:
            posiciones[s] = float(draw(st.integers(0, int(max(1, 0.6 * efectivo / precios[s])))))
    cuenta = EstadoCuenta(
        efectivo=efectivo, posiciones=posiciones, precios=precios,
        pnl_dia=draw(st.floats(-0.022, 0.03)) * efectivo,
        maximo_historico=efectivo * draw(st.floats(1.0, 1.15)) if draw(st.booleans()) else None,
        ordenes_hoy=draw(st.sampled_from([0, 0, 0, 2, 12])),
    )
    peso = st.one_of(st.floats(-0.3, 1.2), st.just(0.0), st.floats(0, 0.3),
                     st.sampled_from([float("nan"), float("inf")]))
    pesos = {s: draw(peso) for s in simbolos if draw(st.integers(0, 3)) > 0}
    if draw(st.integers(0, 5)) == 0:
        pesos["ZZ"] = 0.1
    hoy = date(2026, 10, draw(st.sampled_from([14, 15, 16, 19, 20, 21, 22, 23, 24])))
    hora = draw(st.sampled_from([time(8, 0), time(9, 30), time(10, 0), time(12, 0), time(14, 0), time(15, 59),
                                 time(16, 0), time(18, 0)]))
    ultima = {}
    for s in simbolos:
        k = draw(st.sampled_from([0, 0, 1, 1, 1, 2, 4, -1]))
        if k >= 0:
            ultima[s] = date.fromordinal(hoy.toordinal() - k)
    contexto = ContextoMercado(
        momento_ejecucion=datetime.combine(hoy, hora), sesiones=SESIONES, ultima_fecha_dato=ultima,
        calidad_datos_ok=draw(st.integers(0, 15)) > 0,
        cierres_anticipados={hoy: time(13, 0)} if draw(st.integers(0, 6)) == 0 else {},
    )
    tema_normal = draw(st.floats(0.1, 0.9))
    params = ParametrosRiesgo(
        tope_posicion_etf=draw(st.floats(0.05, 0.6)),
        tope_posicion_accion=draw(st.floats(0.02, 0.4)),
        exposicion_bruta_max=draw(st.floats(0.3, 1.0)),
        topes_tema={"cadena_ia": tema_normal, "energia": draw(st.floats(0.05, 0.9))},
        topes_tema_burbuja={"cadena_ia": tema_normal * draw(st.floats(0.2, 1.0))},
        tope_capa=draw(st.floats(0.05, 0.5)),
        topes_capa_especificos={"L01": draw(st.floats(0.05, 0.5))} if draw(st.booleans()) else {},
        benchmark_correlacion=BENCH,
        tope_correlacion_portafolio=draw(st.one_of(st.none(), st.floats(0.3, 0.99))),
        umbral_correlacion_pareja=draw(st.floats(0.5, 0.95)),
        tope_suma_pareja=draw(st.floats(0.05, 0.6)),
        exigir_matriz_correlacion=draw(st.integers(0, 2)) == 0,
        lista_negra=frozenset(draw(st.sets(st.sampled_from(simbolos), max_size=2))),
        lista_blanca=None if draw(st.booleans()) else frozenset(draw(st.sets(st.sampled_from(simbolos)))),
        listas_negras={"NS-CMIC": frozenset(draw(st.sets(st.sampled_from(simbolos), max_size=1)))},
        max_ordenes_dia=draw(st.sampled_from([0, 1, 3, 10, 20, 20])),
        faltantes_como_cero=draw(st.booleans()),
        valor_minimo_orden=draw(st.sampled_from([0.0, 1.0, 50.0])),
        decimales_fraccion=draw(st.sampled_from([0, 2, 6])),
    )
    inter = EstadoInterruptores(kill_switch=draw(st.integers(0, 20)) == 0, burbuja_activa=draw(st.booleans()))
    cov = None
    if draw(st.integers(0, 4)) > 0:
        k = draw(st.integers(1, 3))
        cargas = [[draw(st.floats(-0.03, 0.03)) for _ in range(k)] for _ in simbolos]
        idio = [draw(st.floats(0.0, 0.03)) for _ in simbolos]
        cov = _cov_factorial(simbolos, cargas, idio)
        if draw(st.integers(0, 4)) == 0:
            fuera = draw(st.sampled_from(simbolos))
            cov = cov.drop(index=fuera, columns=fuera)
    return Escenario(pesos, cuenta, catalogo, contexto, params, inter, cov)


@settings(max_examples=10_000, deadline=None, derandomize=True, database=None,
          suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large, HealthCheck.filter_too_much])
@given(escenarios())
def test_propiedad_ninguna_salida_viola_topes(e: Escenario):
    res = evaluar(e.pesos, e.cuenta, e.catalogo, e.contexto, e.params, e.inter, e.cov)
    event("operable" if res.operable else "detenido")
    if res.operable:
        event("con órdenes" if res.ordenes() else "sin órdenes")
        event("con recortes" if any(d.estado == "recortada" for d in res.decisiones.values()) else "sin recortes")
    errores = verificar(e, res)
    assert not errores, errores


# ----------------------------------------------------------------------------- secuencias con choques

def _escenario_secuencia(rng: np.random.Generator):
    n = int(rng.integers(3, 9))
    simbolos = [f"S{i}" for i in range(n)] + [BENCH]
    catalogo = {
        s: Instrumento(s, tipo="etf" if s == BENCH or rng.random() < 0.3 else "accion",
                       capa=None if s == BENCH else str(rng.choice(["L01", "L02", "L03"])),
                       temas=frozenset({"cadena_ia"}) if s == BENCH or rng.random() < 0.8 else frozenset(),
                       admite_fraccion=bool(rng.random() < 0.5))
        for s in simbolos
    }
    precios = {s: float(rng.uniform(10, 800)) for s in simbolos}
    cargas = rng.normal(0.012, 0.005, size=(len(simbolos), 1))
    cov = _cov_factorial(simbolos, cargas, rng.uniform(0.005, 0.02, len(simbolos)))
    return simbolos, catalogo, precios, cov


def test_secuencias_con_choque_simultaneo():
    rng = np.random.default_rng(20261022)
    params = ParametrosRiesgo(benchmark_correlacion=BENCH, tope_correlacion_portafolio=0.95)
    evaluaciones = detenidas = 0
    for _ in range(1_000):
        simbolos, catalogo, precios, cov = _escenario_secuencia(rng)
        capital0 = float(rng.uniform(2_000, 200_000))
        cuenta = EstadoCuenta(efectivo=capital0, precios=dict(precios), maximo_historico=capital0,
                              capital_inicial_experimento=capital0, capital_inicio_dia=capital0)
        dia_choque = int(rng.integers(0, 10))
        for dia in range(10):
            hoy = SESIONES[5 + dia]
            ctx = ContextoMercado(datetime.combine(hoy, time(9, 35)), SESIONES,
                                  {s: SESIONES[4 + dia] for s in simbolos})
            pesos = {s: float(rng.uniform(0, 0.5)) for s in simbolos if rng.random() < 0.7}
            inter = EstadoInterruptores(burbuja_activa=bool(rng.random() < 0.3))
            res = evaluar(pesos, cuenta, catalogo, ctx, params, inter, cov)
            e = Escenario(pesos, cuenta, catalogo, ctx, params, inter, cov)
            errores = verificar(e, res)
            assert not errores, (dia, errores)
            evaluaciones += 1
            detenidas += not res.operable
            # Ejecuta al precio actual y mueve el mercado; el día del choque todas las capas caen a la vez.
            for s, orden in res.ordenes().items():
                cuenta.efectivo -= orden * cuenta.precios[s]
                cuenta.posiciones[s] = cuenta.posiciones.get(s, 0.0) + orden
            cuenta.ordenes_hoy = 0
            antes = cuenta.capital
            factor = rng.normal(0.0, 0.02) + (-0.25 if dia == dia_choque else 0.0)
            for s in simbolos:
                cuenta.precios[s] *= max(0.05, 1 + factor + rng.normal(0, 0.01))
            despues = cuenta.capital
            cuenta.pnl_dia = despues - antes
            cuenta.capital_inicio_dia = antes
            cuenta.maximo_historico = max(cuenta.maximo_historico, despues)
            assert cuenta.efectivo >= -1e-6 * capital0, "apalancamiento: efectivo negativo"
    assert evaluaciones == 10_000
    assert detenidas > 0  # los choques sí disparan pérdida diaria / drawdown
