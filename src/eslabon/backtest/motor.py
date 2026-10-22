"""Motor de backtest de pesos diarios: estrategia -> gestor de riesgo -> órdenes -> ejecución en t+1 (apertura).

Paridad con producción (`FUNCIONAL.md` §4, escenario A): una estrategia es `funcion(vista) -> pesos_objetivo`, donde
`vista = panel.vista(t)` solo trae datos con fecha <= t. Al cierre de `t` se deciden los pesos, el gestor de riesgo
(`eslabon.riesgo.evaluar`) los convierte en cantidades con los precios de cierre de `t`, y las órdenes se ejecutan a
la **apertura de t+1** con el modelo de costos del broker. La decisión del último día no se ejecuta.

El recorrido es un ciclo diario (no 100 % vectorizado) porque las acciones enteras, el efectivo, los costos mínimos por
orden y el gestor dependen de la trayectoria; dentro de cada día las cuentas son con numpy.

Contabilidad en precios CRUDOS: los splits multiplican las acciones y los dividendos entran como efectivo (neto de la
retención del mercado) el día ex. Las estrategias ven precios ajustados point-in-time.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import datetime, time
from typing import Callable, Iterable, Mapping

import numpy as np
import pandas as pd

from eslabon.datos import Panel, VistaDatos
from eslabon.riesgo import (
    ContextoMercado,
    EstadoCuenta,
    EstadoInterruptores,
    Instrumento,
    ParametrosRiesgo,
    evaluar,
    senal_burbuja,
)

from .costos import ModeloCostos

Estrategia = Callable[[VistaDatos], Mapping[str, float]]
DECIMALES_FRACCION = 6


@dataclass
class ConfigBacktest:
    capital: float = 1_100.0  # USD reales (270 / 540 / 1,100 ~ 5 / 10 / 20 mil MXN)
    costos: ModeloCostos = field(default_factory=ModeloCostos)
    rebalanceo: str | Iterable = "mensual"  # diario | semanal | mensual | inicio | lista de fechas
    usar_gestor: bool = True  # False solo para benchmarks (buy & hold)
    parametros_riesgo: ParametrosRiesgo | None = None
    catalogo: Mapping[str, Instrumento] | None = None  # None -> todos como ETF con fracción (si el broker la da)
    interruptores: EstadoInterruptores | Callable[[VistaDatos], EstadoInterruptores] | None = None
    ventana_covarianza: int = 60
    topes_perdida: bool = True  # pasa pnl/drawdown/pérdida total al gestor (False: no los evalúa)
    ventana_vol_deslizamiento: int = 20
    hora_ejecucion: time = time(9, 30)
    desde: str | pd.Timestamp | None = None  # primera fecha del backtest (antes solo sirve de historia)


@dataclass
class ResultadoBacktest:
    equity: pd.Series  # neta de costos, al cierre
    efectivo: pd.Series
    posiciones: pd.DataFrame  # cantidades al cierre
    operaciones: pd.DataFrame
    decisiones: pd.DataFrame
    eventos: pd.DataFrame
    capital_inicial: float
    costo_fx_entrada: float
    config: ConfigBacktest = field(repr=False)

    @property
    def retornos(self) -> pd.Series:
        return self.equity.pct_change().dropna()

    def costos_pagados(self) -> pd.Series:
        cols = ["comision", "spread", "deslizamiento", "sec", "taf", "impuesto"]
        s = self.operaciones[cols].sum() if len(self.operaciones) else pd.Series(0.0, index=cols)
        s["fx_entrada"] = self.costo_fx_entrada
        s["total"] = float(s[cols].sum()) + self.costo_fx_entrada
        return s

    def rotacion_anual(self) -> float:
        """(Compras + ventas) / 2 / equity media, anualizada (252 sesiones)."""
        if not len(self.operaciones) or len(self.equity) < 2:
            return 0.0
        operado = self.operaciones["valor"].abs().sum() / 2
        return float(operado / self.equity.mean() * 252 / (len(self.equity) - 1))

    def equity_neta_salida_fx(self) -> float:
        """Equity final si se regresara a MXN (paga el costo FX de salida)."""
        final = float(self.equity.iloc[-1])
        return final - self.config.costos.costo_fx(final)


# ----------------------------------------------------------------------------------------------- utilidades

def fechas_rebalanceo(fechas: pd.DatetimeIndex, regla: str | Iterable) -> set[pd.Timestamp]:
    if not isinstance(regla, str):
        return {pd.Timestamp(f) for f in regla}
    serie = pd.Series(fechas, index=fechas)
    if regla == "diario":
        return set(fechas)
    if regla == "inicio":
        return {fechas[0]} if len(fechas) else set()
    if regla in ("semanal", "mensual"):
        periodo = "W-FRI" if regla == "semanal" else "M"
        return set(serie.groupby(fechas.to_period(periodo)).last())
    raise ValueError(f"regla de rebalanceo desconocida: {regla}")


def interruptor_burbuja(simbolo: str = "SMH", mercado: str | None = "SPY") -> Callable[[VistaDatos], EstadoInterruptores]:
    """H-IA5 point-in-time: usa `senal_burbuja` sobre la vista (sin historia suficiente -> activo, conservador)."""

    def _calc(vista: VistaDatos) -> EstadoInterruptores:
        if simbolo not in vista.cierre:
            return EstadoInterruptores(burbuja_activa=True)
        m = vista.cierre[mercado] if mercado and mercado in vista.cierre else None
        return EstadoInterruptores(burbuja_activa=senal_burbuja(vista.cierre[simbolo], m))

    return _calc


def _unidad(inst: Instrumento) -> float:
    return 10.0**-DECIMALES_FRACCION if inst.admite_fraccion else inst.lote


def _trunca(cantidad: float, inst: Instrumento) -> float:
    if cantidad <= 0:
        return 0.0
    if inst.admite_fraccion:
        esc = 10**DECIMALES_FRACCION
        return math.floor(cantidad * esc + 1e-9) / esc
    return math.floor(cantidad / inst.lote + 1e-9) * inst.lote


def _catalogo(config: ConfigBacktest, simbolos: list[str]) -> dict[str, Instrumento]:
    base = dict(config.catalogo) if config.catalogo is not None else {
        s: Instrumento(s, tipo="etf", admite_fraccion=True) for s in simbolos}
    fr = config.costos.broker.admite_fracciones
    return {s: replace(i, admite_fraccion=i.admite_fraccion and fr) for s, i in base.items()}


def _valida_pesos(pesos: Mapping[str, float], simbolos: set[str], t: pd.Timestamp) -> dict[str, float]:
    if not isinstance(pesos, Mapping):
        raise TypeError(f"{t.date()}: la estrategia debe devolver un dict símbolo -> peso")
    desconocidos = set(pesos) - simbolos
    if desconocidos:
        raise ValueError(f"{t.date()}: pesos para símbolos fuera del panel: {sorted(desconocidos)}")
    return {s: float(w) for s, w in pesos.items()}


# ----------------------------------------------------------------------------------------------- motor

def correr_backtest(estrategia: Estrategia, panel: Panel, config: ConfigBacktest | None = None) -> ResultadoBacktest:
    cfg = config or ConfigBacktest()
    if not cfg.capital > 0:
        raise ValueError("el capital debe ser positivo")
    params = cfg.parametros_riesgo or ParametrosRiesgo()
    costos = cfg.costos
    simbolos = panel.simbolos
    sim_set = set(simbolos)
    pos = {s: j for j, s in enumerate(simbolos)}
    catalogo = _catalogo(cfg, simbolos)

    todas = panel.fechas
    fechas = todas if cfg.desde is None else todas[todas >= pd.Timestamp(cfg.desde)]
    if len(fechas) < 2:
        raise ValueError("se necesitan al menos 2 sesiones para el backtest")
    rebal = fechas_rebalanceo(fechas, cfg.rebalanceo)
    sesiones = tuple(f.date() for f in todas)

    ap = panel.apertura.to_numpy(float)
    ci = panel.cierre.to_numpy(float)
    ci_val = panel.cierre.ffill().to_numpy(float)  # valuación con el último cierre conocido
    split = panel.split.to_numpy(float)
    div = panel.dividendo.to_numpy(float)
    rend = panel.ajustado("cierre").pct_change(fill_method=None)
    vol = rend.rolling(cfg.ventana_vol_deslizamiento, min_periods=5).std().to_numpy(float)
    ultima_valida = pd.DataFrame(np.where(panel.cierre.notna(), todas.values[:, None], np.datetime64("NaT", "ns")),
                                 index=todas, columns=simbolos).ffill()
    retencion = np.array([costos.mercado(s).retencion_dividendos for s in simbolos])

    k = len(simbolos)
    q = np.zeros(k)
    fx = costos.costo_fx(cfg.capital)
    efectivo = cfg.capital - fx
    maximo = efectivo
    eq_prev = efectivo
    pendientes: dict[str, float] = {}
    fecha_decision: pd.Timestamp | None = None

    eq_hist, ef_hist, q_hist = [], [], []
    operaciones: list[dict] = []
    decisiones: list[dict] = []
    eventos: list[dict] = []
    i0 = todas.get_loc(fechas[0])

    for n, t in enumerate(fechas):
        i = i0 + n
        # a) acciones corporativas del día ex (antes de la apertura)
        for j in np.nonzero((split[i] != 1.0) | (div[i] != 0.0))[0]:
            s = simbolos[j]
            if split[i, j] != 1.0:
                if q[j] != 0:
                    eventos.append({"fecha": t, "tipo": "split", "simbolo": s,
                                    "detalle": f"razón {split[i, j]:g}: {q[j]:g} -> {q[j] * split[i, j]:g} acciones"})
                q[j] *= split[i, j]
                if s in pendientes:
                    pendientes[s] *= split[i, j]
            if div[i, j] != 0.0 and q[j] != 0:
                bruto = q[j] * div[i, j]
                efectivo += bruto * (1 - retencion[j])
                eventos.append({"fecha": t, "tipo": "dividendo", "simbolo": s,
                                "detalle": f"bruto {bruto:.4f}, retención {bruto * retencion[j]:.4f}"})

        # b) ejecutar a la apertura las órdenes decididas al cierre anterior (ventas primero)
        if pendientes:
            for s, dq in sorted(pendientes.items(), key=lambda x: (x[1] > 0, x[0])):
                j = pos[s]
                precio = ap[i, j]
                if not (precio > 0 and math.isfinite(precio)):
                    eventos.append({"fecha": t, "tipo": "orden_no_ejecutada", "simbolo": s,
                                    "detalle": f"sin precio de apertura; orden {dq:+g} cancelada"})
                    continue
                if dq < 0:
                    dq = -min(-dq, q[j])
                else:
                    dq = _ajusta_a_efectivo(s, dq, precio, efectivo, catalogo[s], costos, vol[i - 1, j], eventos, t)
                if dq == 0:
                    continue
                c = costos.costo_orden(s, dq, precio, vol[i - 1, j] if i > 0 else None)
                q[j] += dq
                if abs(q[j]) < 1e-12:
                    q[j] = 0.0
                efectivo -= dq * precio + c.total
                operaciones.append({"fecha_decision": fecha_decision, "fecha": t, "simbolo": s, "cantidad": dq,
                                    "precio": precio, "valor": dq * precio, **c.como_dict()})
            pendientes = {}

        # c) valuación al cierre
        equity = efectivo + float(np.nansum(q * np.where(q != 0, ci_val[i], 0.0)))
        eq_hist.append(equity)
        ef_hist.append(efectivo)
        q_hist.append(q.copy())

        # d) decisión al cierre de t (se ejecuta en t+1)
        if t in rebal and n < len(fechas) - 1:
            vista = panel.vista(t)
            pesos = _valida_pesos(estrategia(vista), sim_set, t)
            precios = {s: float(ci_val[i, j]) for s, j in pos.items() if math.isfinite(ci_val[i, j])}
            if cfg.usar_gestor:
                pendientes = _pasa_por_gestor(
                    pesos, q, efectivo, precios, equity, eq_prev, maximo, cfg, params, catalogo, vista,
                    i, todas, fechas[n + 1], sesiones, ultima_valida, rend, simbolos, decisiones, eventos, t)
            else:
                pendientes = _sin_gestor(pesos, q, equity, precios, catalogo, pos, t)
            fecha_decision = t
        maximo = max(maximo, equity)
        eq_prev = equity

    return ResultadoBacktest(
        equity=pd.Series(eq_hist, index=fechas, name="equity"),
        efectivo=pd.Series(ef_hist, index=fechas, name="efectivo"),
        posiciones=pd.DataFrame(q_hist, index=fechas, columns=simbolos),
        operaciones=pd.DataFrame(operaciones, columns=[
            "fecha_decision", "fecha", "simbolo", "cantidad", "precio", "valor", "comision", "spread",
            "deslizamiento", "sec", "taf", "impuesto", "total"]),
        decisiones=pd.DataFrame(decisiones, columns=[
            "fecha", "simbolo", "estado", "peso_solicitado", "peso_final", "cantidad_actual", "cantidad_final",
            "congelada", "motivos"]),
        eventos=pd.DataFrame(eventos, columns=["fecha", "tipo", "simbolo", "detalle"]),
        capital_inicial=cfg.capital, costo_fx_entrada=fx, config=cfg,
    )


def _ajusta_a_efectivo(s, dq, precio, efectivo, inst, costos: ModeloCostos, vol_d, eventos, t) -> float:
    """Recorta una compra para que compra + costos no deje el efectivo negativo (la apertura pudo subir)."""
    original = dq

    def total(x: float) -> float:
        return x * precio + costos.costo_orden(s, x, precio, vol_d).total

    for _ in range(4):
        if dq <= 0 or total(dq) <= efectivo + 1e-9:
            break
        tasa = costos.costo_orden(s, dq, precio, vol_d).total / (dq * precio)
        dq = _trunca(max(efectivo, 0.0) / (precio * (1 + tasa)), inst)
    paso = _unidad(inst)
    while dq > 0 and total(dq) > efectivo + 1e-9:
        dq = _trunca(dq - paso, inst)
    if dq < original:
        eventos.append({"fecha": t, "tipo": "recorte_por_efectivo", "simbolo": s,
                        "detalle": f"compra {original:g} -> {dq:g} (efectivo {efectivo:,.2f} a la apertura)"})
    return dq


def _pasa_por_gestor(pesos, q, efectivo, precios, equity, eq_prev, maximo, cfg, params, catalogo, vista, i, todas,
                     siguiente, sesiones, ultima_valida, rend, simbolos, decisiones, eventos, t) -> dict[str, float]:
    posiciones = {s: float(q[j]) for j, s in enumerate(simbolos) if q[j] != 0}
    if cfg.topes_perdida:
        cuenta = EstadoCuenta(efectivo=efectivo, posiciones=posiciones, precios=precios,
                              pnl_dia=equity - eq_prev, capital_inicio_dia=eq_prev, maximo_historico=maximo,
                              capital_inicial_experimento=cfg.capital)
    else:
        cuenta = EstadoCuenta(efectivo=efectivo, posiciones=posiciones, precios=precios)
    ult = ultima_valida.iloc[i]
    contexto = ContextoMercado(
        momento_ejecucion=datetime.combine(siguiente.date(), cfg.hora_ejecucion), sesiones=sesiones,
        ultima_fecha_dato={s: pd.Timestamp(f).date() for s, f in ult.items() if pd.notna(f)})
    inter = cfg.interruptores
    inter = inter(vista) if callable(inter) else (inter or EstadoInterruptores())
    cov = None
    ventana = rend.iloc[max(0, i - cfg.ventana_covarianza + 1): i + 1].dropna(axis=1, how="any")
    if len(ventana) >= cfg.ventana_covarianza and ventana.shape[1] >= 1:
        cov = ventana.cov()
    res = evaluar(pesos, cuenta, catalogo, contexto, params, inter, cov)
    if not res.operable:
        eventos.append({"fecha": t, "tipo": "paro_global", "simbolo": None,
                        "detalle": " | ".join(res.motivos_globales)})
    for s, d in res.decisiones.items():
        decisiones.append({"fecha": t, "simbolo": s, "estado": d.estado, "peso_solicitado": d.peso_solicitado,
                           "peso_final": d.peso_final, "cantidad_actual": d.cantidad_actual,
                           "cantidad_final": d.cantidad_final, "congelada": d.congelada,
                           "motivos": " | ".join(d.motivos)})
    return res.ordenes()


def _sin_gestor(pesos, q, equity, precios, catalogo, pos, t) -> dict[str, float]:
    """Solo para benchmarks: pesos -> cantidades truncadas, sin cortos ni apalancamiento."""
    if any(w < 0 for w in pesos.values()) or sum(w for w in pesos.values() if math.isfinite(w)) > 1 + 1e-9:
        raise ValueError(f"{t.date()}: sin gestor solo se aceptan pesos >= 0 que sumen <= 1")
    ordenes = {}
    for s, j in pos.items():
        w = pesos.get(s, 0.0)
        if not math.isfinite(w) or s not in precios:
            continue
        objetivo = _trunca(w * equity / precios[s], catalogo[s])
        if abs(objetivo - q[j]) > 1e-12:
            ordenes[s] = objetivo - q[j]
    return ordenes


# ----------------------------------------------------------------------------------------------- auditoría

def auditar_look_ahead(
    fabrica: Callable[[Panel], Estrategia], panel: Panel, fechas: Iterable | None = None,
    n_fechas: int = 12, semilla: int = 0, tol: float = 1e-10,
) -> list[str]:
    """Detecta estrategias que miran el futuro aunque sea por fuera de la vista (p. ej. indicadores precalculados
    sobre toda la serie): compara la decisión en `t` con la estrategia construida sobre el panel completo contra la
    construida sobre `panel.truncar(t)`. Devuelve la lista de discrepancias (vacía = sin look-ahead detectado)."""
    if fechas is None:
        rng = np.random.default_rng(semilla)
        candidatas = panel.fechas[len(panel.fechas) // 5: -1]
        fechas = sorted(rng.choice(candidatas, size=min(n_fechas, len(candidatas)), replace=False))
    completa = fabrica(panel)
    problemas = []
    for t in fechas:
        t = pd.Timestamp(t)
        a = dict(completa(panel.vista(t)))
        b = dict(fabrica(panel.truncar(t))(panel.truncar(t).vista(t)))
        for s in sorted(set(a) | set(b)):
            x, y = float(a.get(s, 0.0)), float(b.get(s, 0.0))
            if not (abs(x - y) <= tol or (math.isnan(x) and math.isnan(y))):
                problemas.append(f"{t.date()} {s}: {x:.6g} con el panel completo vs {y:.6g} con datos <= t")
    return problemas
