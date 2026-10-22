"""Gestor de riesgo determinista: pesos objetivo -> cantidades aprobadas, recortadas o rechazadas.

Orden de los controles (todos, salvo los globales, solo pueden BAJAR pesos; por eso un control posterior nunca rompe
uno anterior):
  1. Globales (kill switch, pérdidas, calidad de datos, día de sesión, cuenta válida) -> no se opera.
  2. Por instrumento: catálogo, sin cortos, datos frescos, horario, precio (congelan la posición); lista
     blanca/negra/NS-CMIC y tipo prohibido (solo se permite reducir).
  3. Tope por posición -> por capa -> por tema (H-IA5 baja el tope) -> datos de correlación -> parejas
     correlacionadas -> exposición bruta -> órdenes por día.
  4. Conversión a cantidades (acciones enteras/lote o fracción truncada) y valor mínimo de orden.
  5. Correlación del portafolio vs benchmark (en cantidades, porque no es monótona).
  6. Verificación final: si algún tope queda roto sin que lo expliquen posiciones congeladas, ErrorGestorRiesgo.

Las reducciones nunca se bloquean por el tope de órdenes por día (salir no se impide); sí cuentan contra él.
"""

from __future__ import annotations

import bisect
import math
from dataclasses import dataclass, field
from typing import Mapping

import numpy as np
import pandas as pd

from .modelos import (
    APROBADA,
    RECHAZADA,
    RECORTADA,
    ContextoMercado,
    Decision,
    EstadoCuenta,
    EstadoInterruptores,
    Instrumento,
    ResultadoRiesgo,
)
from .parametros import ParametrosRiesgo

TOL = 1e-9  # comparación de pesos dentro del algoritmo
TOL_VERIFICACION = 1e-7  # holgura de la verificación final (redondeos de punto flotante)
VARIANZA_MINIMA = 1e-18  # por debajo, la varianza se trata como 0 (evita underflow en correlaciones)


class ErrorGestorRiesgo(RuntimeError):
    """El gestor produjo una salida que viola un tope: es un bug y nunca se ignora."""


@dataclass
class _Linea:
    simbolo: str
    inst: Instrumento | None
    precio: float
    q0: float
    w0: float
    solicitado: float
    w: float
    congelada: bool = False
    puede_aumentar: bool = True
    motivos: list[str] = field(default_factory=list)
    info: list[str] = field(default_factory=list)
    q: float = 0.0

    def recorta(self, nuevo: float, motivo: str) -> None:
        nuevo = max(nuevo, 0.0)
        if nuevo < self.w - TOL:
            self.motivos.append(f"{motivo}: {self.w:.2%} -> {nuevo:.2%}")
        self.w = min(self.w, nuevo)


# --------------------------------------------------------------------------------------------- utilidades

def _finito(x: object) -> bool:
    return isinstance(x, (int, float, np.floating, np.integer)) and math.isfinite(float(x))


def antiguedad_en_sesiones(ultima: object, sesion: object, sesiones: tuple) -> int:
    """Sesiones del calendario en (ultima, sesion]. 0 = dato de la misma sesión; 1 = de la sesión anterior."""
    return bisect.bisect_right(sesiones, sesion) - bisect.bisect_right(sesiones, ultima)


def _en_horario(inst: Instrumento, contexto: ContextoMercado) -> bool:
    momento = contexto.momento_ejecucion
    cierre = inst.cierre
    anticipado = contexto.cierres_anticipados.get(momento.date())
    if anticipado is not None:
        cierre = min(cierre, anticipado)
    return inst.apertura <= momento.time() < cierre


def _tope_posicion(inst: Instrumento, p: ParametrosRiesgo) -> float:
    return p.tope_posicion_etf if inst.tipo == "etf" else p.tope_posicion_accion


def _redondea_cantidad(linea: _Linea, objetivo: float, p: ParametrosRiesgo) -> float:
    """Trunca hacia abajo: nunca redondea hacia arriba (así el redondeo no rompe topes)."""
    if objetivo <= 0:
        return 0.0
    assert linea.inst is not None
    if linea.inst.admite_fraccion:
        escala = 10 ** p.decimales_fraccion
        return math.floor(objetivo * escala + 1e-9) / escala
    lote = linea.inst.lote
    return math.floor(objetivo / lote + 1e-9) * lote


def _ajusta_grupo(lineas: list[_Linea], tope: float, etiqueta: str, alertas: list[str]) -> None:
    """Baja el grupo al tope: primero recorta proporcionalmente los aumentos; si no basta, reduce lo ajustable."""
    exceso = sum(l.w for l in lineas) - tope
    if exceso <= TOL:
        return
    ajustables = [l for l in lineas if not l.congelada]
    aumentos = [(l, l.w - l.w0) for l in ajustables if l.w > l.w0]
    suma_aumentos = sum(a for _, a in aumentos)
    if suma_aumentos >= exceso:
        factor = exceso / suma_aumentos
        for l, a in aumentos:
            l.recorta(l.w - a * factor, etiqueta)
        return
    for l, _ in aumentos:
        l.recorta(l.w0, etiqueta)
    exceso -= suma_aumentos
    disponible = sum(l.w for l in ajustables)
    if disponible > exceso + TOL:
        factor = 1.0 - exceso / disponible
        for l in ajustables:
            l.recorta(l.w * factor, etiqueta)
    else:
        for l in ajustables:
            l.recorta(0.0, etiqueta)
        congelado = sum(l.w for l in lineas if l.congelada)
        alertas.append(
            f"{etiqueta}: las posiciones congeladas suman {congelado:.2%} y no se pueden tocar hoy; "
            "el resto del grupo queda en 0"
        )


class _Covarianza:
    """Matriz de covarianza validada con acceso rápido por símbolo."""

    def __init__(self, cov: pd.DataFrame):
        if not isinstance(cov, pd.DataFrame) or list(cov.index) != list(cov.columns):
            raise ValueError("la matriz debe ser un DataFrame cuadrado con los mismos símbolos en filas y columnas")
        m = cov.to_numpy(dtype=float)
        if not np.all(np.isfinite(m)):
            raise ValueError("la matriz tiene valores no finitos")
        if not np.allclose(m, m.T, atol=1e-12, rtol=1e-9):
            raise ValueError("la matriz no es simétrica")
        if np.any(np.diag(m) < 0):
            raise ValueError("la matriz tiene varianzas negativas")
        self.m = m
        self.pos = {s: i for i, s in enumerate(cov.index)}

    def __contains__(self, s: str) -> bool:
        return s in self.pos

    def correlacion(self, a: str, b: str) -> float:
        """Correlación de la pareja; con varianza ~0 (< 1e-18) se toma 0."""
        i, j = self.pos[a], self.pos[b]
        if self.m[i, i] <= VARIANZA_MINIMA or self.m[j, j] <= VARIANZA_MINIMA:
            return 0.0
        return float(self.m[i, j] / (math.sqrt(self.m[i, i]) * math.sqrt(self.m[j, j])))

    def correlacion_portafolio(self, pesos: Mapping[str, float], benchmark: str) -> float:
        """Correlación del portafolio (pesos sobre activos de la matriz) contra el benchmark. Sin riesgo -> 0."""
        items = [(self.pos[s], w) for s, w in pesos.items() if w != 0 and s in self.pos]
        if not items:
            return 0.0
        idx = np.array([i for i, _ in items])
        w = np.array([x for _, x in items], dtype=float)
        b = self.pos[benchmark]
        var_p = float(w @ self.m[np.ix_(idx, idx)] @ w)
        var_b = float(self.m[b, b])
        if var_p <= VARIANZA_MINIMA or var_b <= VARIANZA_MINIMA:
            return 0.0
        return float(w @ self.m[idx, b] / (math.sqrt(var_p) * math.sqrt(var_b)))


# --------------------------------------------------------------------------------------------- controles

def _controles_globales(
    cuenta: EstadoCuenta, contexto: ContextoMercado, p: ParametrosRiesgo, interruptores: EstadoInterruptores
) -> list[str]:
    motivos: list[str] = []
    if not _finito(cuenta.efectivo):
        motivos.append("el efectivo de la cuenta no es un número válido")
    for s, q in sorted(cuenta.posiciones.items()):
        if not _finito(q):
            motivos.append(f"la posición de {s} no es un número válido")
            continue
        if q < 0:
            motivos.append(f"hay una posición corta en {s}; requiere revisión manual (no operamos en corto)")
        if q != 0 and not (_finito(cuenta.precios.get(s)) and cuenta.precios[s] > 0):
            motivos.append(f"falta un precio válido para la posición de {s}; no se puede calcular el capital")
    if motivos:
        return motivos
    capital = cuenta.capital
    if capital <= 0:
        return [f"el capital ({capital:,.2f}) no es positivo"]

    if interruptores.kill_switch:
        motivos.append("kill switch activo: no se envía nada nuevo hasta que Kike lo quite")
    base_dia = cuenta.capital_inicio_dia if cuenta.capital_inicio_dia else capital - cuenta.pnl_dia
    if base_dia > 0 and cuenta.pnl_dia / base_dia <= -p.perdida_diaria_max:
        motivos.append(
            f"pérdida del día {cuenta.pnl_dia / base_dia:.2%} alcanza el tope de {p.perdida_diaria_max:.1%}: "
            "no se opera el resto del día"
        )
    if cuenta.maximo_historico and cuenta.maximo_historico > 0:
        dd = capital / cuenta.maximo_historico - 1
        if dd <= -p.drawdown_max:
            motivos.append(
                f"drawdown {dd:.2%} desde el máximo alcanza el tope de {p.drawdown_max:.1%}: "
                "estrategia en pausa hasta revisión de Kike"
            )
    if cuenta.capital_inicial_experimento and cuenta.capital_inicial_experimento > 0:
        total = capital / cuenta.capital_inicial_experimento - 1
        if total <= -p.perdida_total_max:
            motivos.append(
                f"pérdida total del experimento {total:.2%} alcanza el tope de {p.perdida_total_max:.1%}: "
                "fin del experimento"
            )
    if not contexto.calidad_datos_ok:
        motivos.append("la calidad de datos falló hoy: no se opera")
    if contexto.momento_ejecucion.date() not in contexto.sesiones:
        motivos.append(f"{contexto.momento_ejecucion.date()} no es día de sesión en el calendario")
    return motivos


def _resultado_detenido(
    pesos: Mapping[str, float], cuenta: EstadoCuenta, motivos: list[str], p: ParametrosRiesgo
) -> ResultadoRiesgo:
    try:
        capital = cuenta.capital
    except Exception:  # noqa: BLE001 - el capital puede no calcularse; se reporta como nan, no se oculta
        capital = float("nan")
    capital_ok = _finito(capital) and capital > 0
    simbolos = sorted(set(pesos) | {s for s, q in cuenta.posiciones.items() if q != 0})
    decisiones = {}
    for s in simbolos:
        q0 = float(cuenta.posiciones.get(s, 0.0)) if _finito(cuenta.posiciones.get(s, 0.0)) else float("nan")
        precio = cuenta.precios.get(s, float("nan"))
        if q0 == 0:
            w0 = 0.0
        else:
            w0 = q0 * precio / capital if capital_ok and _finito(precio) else float("nan")
        sol = pesos.get(s, 0.0 if p.faltantes_como_cero else w0)
        decisiones[s] = Decision(
            simbolo=s, estado=RECHAZADA, peso_solicitado=float(sol) if _finito(sol) else float("nan"),
            peso_actual=w0, peso_final=w0, cantidad_actual=q0, cantidad_final=q0, congelada=True,
            motivos=["no se opera hoy (ver motivos globales)"],
        )
    return ResultadoRiesgo(operable=False, capital=capital, decisiones=decisiones, motivos_globales=motivos)


def evaluar(
    pesos_objetivo: Mapping[str, float],
    cuenta: EstadoCuenta,
    catalogo: Mapping[str, Instrumento],
    contexto: ContextoMercado,
    parametros: ParametrosRiesgo | None = None,
    interruptores: EstadoInterruptores | None = None,
    covarianza: pd.DataFrame | None = None,
) -> ResultadoRiesgo:
    """Aplica todos los controles y devuelve la decisión por instrumento. Ver docstring del módulo."""
    p = parametros or ParametrosRiesgo()
    interruptores = interruptores or EstadoInterruptores()

    motivos_globales = _controles_globales(cuenta, contexto, p, interruptores)
    if motivos_globales:
        return _resultado_detenido(pesos_objetivo, cuenta, motivos_globales, p)

    capital = cuenta.capital
    alertas: list[str] = []
    if cuenta.efectivo < 0:
        alertas.append(f"efectivo negativo ({cuenta.efectivo:,.2f}): la exposición bruta lo corrige")
    sesion = contexto.momento_ejecucion.date()
    listas = {"lista negra": p.lista_negra, **{f"lista {k}": v for k, v in p.listas_negras.items()}}

    # ---- 2. Líneas por instrumento
    lineas: dict[str, _Linea] = {}
    for s in sorted(set(pesos_objetivo) | {s for s, q in cuenta.posiciones.items() if q != 0}):
        q0 = float(cuenta.posiciones.get(s, 0.0))
        precio = cuenta.precios.get(s)
        precio = float(precio) if _finito(precio) and precio > 0 else float("nan")
        w0 = q0 * precio / capital if q0 != 0 else 0.0
        if s in pesos_objetivo:
            sol = pesos_objetivo[s]
            sol = float(sol) if _finito(sol) else float("nan")
        else:
            sol = 0.0 if p.faltantes_como_cero else w0
        l = _Linea(simbolo=s, inst=catalogo.get(s), precio=precio, q0=q0, w0=w0, solicitado=sol, w=sol)
        lineas[s] = l
        if s not in pesos_objetivo and p.faltantes_como_cero:
            l.info.append("no viene en los pesos objetivo: se toma como 0 (vender)")

        cambio_pedido = not (math.isfinite(sol) and abs(sol - w0) <= TOL)

        def congela(motivo: str) -> None:
            l.congelada = True
            l.w = l.w0
            if cambio_pedido:
                l.motivos.append(motivo)

        if not math.isfinite(sol):
            congela("peso solicitado inválido (NaN/infinito): se mantiene la posición actual")
            continue
        if sol < 0:
            l.w = 0.0
            l.motivos.append(f"no se permiten cortos: peso {sol:.2%} -> 0.00%")
            cambio_pedido = abs(w0) > TOL
        inst = l.inst
        if inst is None:
            congela(f"{s} no está en el catálogo de instrumentos")
            continue
        if not math.isfinite(precio):
            congela(f"sin precio válido para {s}")
            continue
        ultima = contexto.ultima_fecha_dato.get(s)
        if ultima is None:
            congela("sin fecha del último dato: no se opera el instrumento")
            continue
        if ultima > sesion:
            congela(f"el último dato ({ultima}) es posterior a la sesión de ejecución ({sesion})")
            continue
        antig = antiguedad_en_sesiones(ultima, sesion, contexto.sesiones)
        if antig > p.max_sesiones_antiguedad:
            congela(f"datos viejos: último dato {ultima}, {antig} sesiones de antigüedad (máx. {p.max_sesiones_antiguedad})")
            continue
        if not _en_horario(inst, contexto):
            congela(
                f"fuera de horario: {contexto.momento_ejecucion:%H:%M} ET no está en "
                f"{inst.apertura:%H:%M}-{inst.cierre:%H:%M}"
            )
            continue
        prohibido = []
        if inst.tipo not in p.tipos_permitidos:
            prohibido.append(f"tipo '{inst.tipo}' no permitido")
        if p.lista_blanca is not None and s not in p.lista_blanca:
            prohibido.append("no está en la lista blanca")
        prohibido += [f"está en la {nombre}" for nombre, lista in listas.items() if s in lista]
        if prohibido:
            l.puede_aumentar = False
            if l.w > w0 + TOL:
                l.motivos.append(f"{'; '.join(prohibido)}: solo se permite reducir ({l.w:.2%} -> {w0:.2%})")
            l.w = min(l.w, w0)

    todas = list(lineas.values())

    # ---- 3a. Tope por posición
    for l in todas:
        if not l.congelada and l.inst is not None:
            tope = _tope_posicion(l.inst, p)
            if l.w > tope:
                l.recorta(tope, f"tope por posición ({l.inst.tipo}) de {tope:.1%}")

    # ---- 3b. Por capa
    capas = sorted({l.inst.capa for l in todas if l.inst is not None and l.inst.capa})
    for capa in capas:
        tope = p.topes_capa_especificos.get(capa, p.tope_capa)
        grupo = [l for l in todas if l.inst is not None and l.inst.capa == capa]
        _ajusta_grupo(grupo, tope, f"tope por capa {capa} de {tope:.1%}", alertas)

    # ---- 3c. Por tema (H-IA5)
    topes_tema = p.topes_tema_vigentes(interruptores.burbuja_activa)
    for tema, tope in sorted(topes_tema.items()):
        grupo = [l for l in todas if l.inst is not None and tema in l.inst.temas]
        etiqueta = f"tope por tema '{tema}' de {tope:.1%}"
        if interruptores.burbuja_activa and tema in p.topes_tema_burbuja:
            etiqueta += " (interruptor de burbuja H-IA5 activo)"
        _ajusta_grupo(grupo, tope, etiqueta, alertas)

    # ---- 3d. Datos de correlación
    cov: _Covarianza | None = None
    problema_cov = None
    if covarianza is None:
        problema_cov = "no se proporcionó matriz de covarianza"
    else:
        try:
            cov = _Covarianza(covarianza)
        except ValueError as exc:
            problema_cov = f"matriz de covarianza inválida: {exc}"
        if cov is not None and p.tope_correlacion_portafolio is not None and p.benchmark_correlacion not in cov:
            problema_cov = f"el benchmark {p.benchmark_correlacion} no está en la matriz de covarianza"
            cov = None
    if problema_cov:
        if p.exigir_matriz_correlacion:
            for l in todas:
                if not l.congelada and l.w > l.w0 + TOL:
                    l.motivos.append(f"{problema_cov}: se rechaza el aumento ({l.w:.2%} -> {l.w0:.2%})")
                    l.w = l.w0
        else:
            alertas.append(f"{problema_cov}: no se aplicaron los topes de correlación")
    elif cov is not None:
        for l in todas:
            if not l.congelada and l.w > l.w0 + TOL and l.simbolo not in cov:
                if p.exigir_matriz_correlacion:
                    l.motivos.append(f"{l.simbolo} no está en la matriz de covarianza: se rechaza el aumento")
                    l.w = l.w0
                else:
                    alertas.append(f"{l.simbolo} no está en la matriz de covarianza; su correlación no se controla")

    # ---- 3e. Parejas correlacionadas
    if cov is not None:
        en_cov = [l for l in todas if l.simbolo in cov]
        for i, a in enumerate(en_cov):
            for b in en_cov[i + 1:]:
                rho = cov.correlacion(a.simbolo, b.simbolo)
                if rho > p.umbral_correlacion_pareja:
                    _ajusta_grupo(
                        [a, b], p.tope_suma_pareja,
                        f"pareja {a.simbolo}-{b.simbolo} con correlación {rho:.2f} > {p.umbral_correlacion_pareja:.2f}"
                        f" (tope conjunto {p.tope_suma_pareja:.1%})",
                        alertas,
                    )

    # ---- 3f. Exposición bruta (sin apalancamiento)
    _ajusta_grupo(todas, p.exposicion_bruta_max, f"exposición bruta máxima de {p.exposicion_bruta_max:.1%}", alertas)

    # ---- 3g. Órdenes por día (las reducciones siempre pasan)
    capacidad = p.max_ordenes_dia - cuenta.ordenes_hoy
    reducciones = [l for l in todas if not l.congelada and l.w < l.w0 - TOL]
    aumentos = sorted(
        (l for l in todas if not l.congelada and l.w > l.w0 + TOL), key=lambda l: (-(l.w - l.w0), l.simbolo)
    )
    permitidos = max(0, capacidad - len(reducciones))
    for l in aumentos[permitidos:]:
        l.motivos.append(
            f"tope de {p.max_ordenes_dia} órdenes por día ({cuenta.ordenes_hoy} ya enviadas, "
            f"{len(reducciones)} reducciones primero): se rechaza el aumento"
        )
        l.w = l.w0

    # ---- 4. Cantidades
    for l in todas:
        if l.congelada or abs(l.w - l.w0) <= TOL:
            l.q = l.q0
            continue
        objetivo = l.w * capital / l.precio
        l.q = _redondea_cantidad(l, objetivo, p)
        if l.q > l.q0 and (l.q - l.q0) * l.precio < p.valor_minimo_orden:
            l.motivos.append(f"la orden ({(l.q - l.q0) * l.precio:,.2f}) es menor al mínimo de {p.valor_minimo_orden:,.2f}")
            l.q = l.q0
        elif l.q == l.q0 and l.w > l.w0:
            l.motivos.append("el aumento no alcanza una unidad completa (acción entera/lote): sin orden")
        elif abs(l.q - objetivo) > 1e-9:
            unidad = "acciones enteras" if not l.inst.admite_fraccion else f"{p.decimales_fraccion} decimales"
            if l.inst.lote != 1 and not l.inst.admite_fraccion:
                unidad = f"lotes de {l.inst.lote:g}"
            l.info.append(f"redondeo hacia abajo a {unidad}: {objetivo:.6g} -> {l.q:g}")

    # ---- 5. Correlación del portafolio contra el benchmark
    if cov is not None and p.tope_correlacion_portafolio is not None:
        _paso_correlacion(todas, capital, cov, p, alertas)

    # ---- 6. Verificación y salida
    violaciones = _verifica(todas, capital, cov, p, cuenta, topes_tema, problema_cov)
    if violaciones:
        raise ErrorGestorRiesgo("El gestor iba a violar topes: " + " | ".join(violaciones))

    decisiones = {}
    for l in todas:
        if not l.motivos:
            estado = APROBADA
        elif l.q == l.q0 and not (math.isfinite(l.solicitado) and abs(l.solicitado - l.w0) <= TOL):
            estado = RECHAZADA
        else:
            estado = RECORTADA
        decisiones[l.simbolo] = Decision(
            simbolo=l.simbolo, estado=estado, peso_solicitado=l.solicitado, peso_actual=l.w0,
            peso_final=l.q * l.precio / capital if l.q != 0 else 0.0,
            cantidad_actual=l.q0, cantidad_final=l.q, congelada=l.congelada, motivos=l.motivos + l.info,
        )
    return ResultadoRiesgo(operable=True, capital=capital, decisiones=decisiones, alertas=alertas)


def _pesos_finales(lineas: list[_Linea], capital: float) -> dict[str, float]:
    return {l.simbolo: (l.q * l.precio / capital if l.q != 0 else 0.0) for l in lineas}


def _paso_correlacion(
    lineas: list[_Linea], capital: float, cov: _Covarianza, p: ParametrosRiesgo, alertas: list[str]
) -> None:
    tope = p.tope_correlacion_portafolio
    bench = p.benchmark_correlacion
    assert tope is not None

    def rho() -> float:
        return cov.correlacion_portafolio(_pesos_finales(lineas, capital), bench)

    actual = rho()
    if actual <= tope + TOL:
        return
    etiqueta = f"correlación del portafolio vs {bench} por encima del tope de {tope:.2f}"

    # a) Rechaza, uno por uno, el aumento cuyo retiro deja la correlación más baja.
    while actual > tope + TOL:
        aumentos = [l for l in lineas if not l.congelada and l.q > l.q0 and l.simbolo in cov]
        if not aumentos:
            break
        candidatos = []
        for l in aumentos:
            q = l.q
            l.q = l.q0
            candidatos.append((rho(), l.simbolo, l))
            l.q = q
        _, _, elegido = min(candidatos, key=lambda c: (c[0], c[1]))
        elegido.motivos.append(f"{etiqueta} ({actual:.2f}): se rechaza el aumento")
        elegido.q = elegido.q0
        actual = rho()
    if actual <= tope + TOL:
        return

    # b) Reduce proporcionalmente lo que más se parece al benchmark; si no basta, todo lo ajustable.
    ajustables = [l for l in lineas if not l.congelada and l.q > 0 and l.simbolo in cov]
    grupos = [[l for l in ajustables if cov.correlacion(l.simbolo, bench) > tope], ajustables]
    for grupo in grupos:
        if not grupo:
            continue
        base = {l.simbolo: l.q for l in grupo}
        for k in range(1, 101):
            t = 1 - k / 100
            for l in grupo:
                l.q = _redondea_cantidad(l, base[l.simbolo] * t, p) if t > 0 else 0.0
            if rho() <= tope + TOL:
                break
        for l in grupo:
            if l.q < base[l.simbolo]:
                w_antes = base[l.simbolo] * l.precio / capital
                l.motivos.append(f"{etiqueta}: se reduce {w_antes:.2%} -> {l.q * l.precio / capital:.2%}")
        actual = rho()
        if actual <= tope + TOL:
            return
    alertas.append(f"{etiqueta}: sigue en {actual:.2f} por posiciones congeladas que no se pueden tocar hoy")


def _verifica(
    lineas: list[_Linea], capital: float, cov: _Covarianza | None, p: ParametrosRiesgo,
    cuenta: EstadoCuenta, topes_tema: dict[str, float], problema_cov: str | None,
) -> list[str]:
    """Revisa la cartera final. Un grupo excedido solo es aceptable si todo lo ajustable del grupo quedó en 0."""
    v: list[str] = []
    w = _pesos_finales(lineas, capital)
    tol = TOL_VERIFICACION

    def grupo_ok(grupo: list[_Linea], tope: float, nombre: str) -> None:
        if sum(w[l.simbolo] for l in grupo) > tope + tol and any(l.q != 0 for l in grupo if not l.congelada):
            v.append(f"{nombre} excedido")

    for l in lineas:
        if l.q < 0:
            v.append(f"{l.simbolo} quedó en corto")
        if l.congelada and l.q != l.q0:
            v.append(f"{l.simbolo} estaba congelada y cambió")
        if l.congelada or l.inst is None:
            continue
        if w[l.simbolo] > _tope_posicion(l.inst, p) + tol:
            v.append(f"{l.simbolo} excede el tope por posición")
        if not l.puede_aumentar and l.q > l.q0:
            v.append(f"{l.simbolo} prohibido y aumentó")
        if l.q != l.q0 and not l.inst.admite_fraccion:
            unidades = l.q / l.inst.lote
            if abs(unidades - round(unidades)) > 1e-9:
                v.append(f"{l.simbolo} no respeta acciones enteras/lote")
        if l.q > l.q0 and problema_cov and p.exigir_matriz_correlacion:
            v.append(f"{l.simbolo} aumentó sin matriz de correlación válida")
        if l.q > l.q0 and cov is not None and l.simbolo not in cov and p.exigir_matriz_correlacion:
            v.append(f"{l.simbolo} aumentó sin estar en la matriz de covarianza")
    grupo_ok(lineas, p.exposicion_bruta_max, "exposición bruta")
    for capa in {l.inst.capa for l in lineas if l.inst is not None and l.inst.capa}:
        tope = p.topes_capa_especificos.get(capa, p.tope_capa)
        grupo_ok([l for l in lineas if l.inst is not None and l.inst.capa == capa], tope, f"capa {capa}")
    for tema, tope in topes_tema.items():
        grupo_ok([l for l in lineas if l.inst is not None and tema in l.inst.temas], tope, f"tema {tema}")
    aumentos = sum(1 for l in lineas if l.q > l.q0)
    if aumentos > max(0, p.max_ordenes_dia - cuenta.ordenes_hoy):
        v.append("tope de órdenes por día excedido")
    if cov is not None:
        en_cov = [l for l in lineas if l.simbolo in cov]
        for i, a in enumerate(en_cov):
            for b in en_cov[i + 1:]:
                if cov.correlacion(a.simbolo, b.simbolo) > p.umbral_correlacion_pareja:
                    grupo_ok([a, b], p.tope_suma_pareja, f"pareja {a.simbolo}-{b.simbolo}")
        if p.tope_correlacion_portafolio is not None:
            rho = cov.correlacion_portafolio(w, p.benchmark_correlacion)
            if rho > p.tope_correlacion_portafolio + 1e-6 and any(l.q != 0 for l in en_cov if not l.congelada):
                v.append(f"correlación del portafolio {rho:.3f} excede el tope")
    return v
