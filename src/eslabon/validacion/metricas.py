"""Sharpe, Probabilistic Sharpe Ratio y Deflated Sharpe Ratio (Bailey y López de Prado 2012, 2014).

Convención: las funciones `*_por_periodo` y PSR/DSR trabajan con el Sharpe **no anualizado** (en la frecuencia de los
rendimientos), como en los artículos. La curtosis es la **no excedente** (normal = 3).
"""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

_NORMAL = NormalDist()
EULER_MASCHERONI = 0.5772156649015329
PERIODOS_POR_ANIO = 252


def _arreglo(retornos) -> np.ndarray:
    r = np.asarray(retornos, dtype=float).ravel()
    r = r[np.isfinite(r)]
    if r.size < 2:
        raise ValueError("se necesitan al menos 2 rendimientos finitos")
    return r


def sharpe_por_periodo(retornos, tasa_libre: float = 0.0) -> float:
    """Media / desviación estándar (ddof=1) de los rendimientos en exceso, sin anualizar."""
    r = _arreglo(retornos) - tasa_libre
    sd = r.std(ddof=1)
    return 0.0 if sd == 0 else float(r.mean() / sd)


def sharpe_anualizado(retornos, periodos_por_anio: int = PERIODOS_POR_ANIO, tasa_libre: float = 0.0) -> float:
    return sharpe_por_periodo(retornos, tasa_libre) * math.sqrt(periodos_por_anio)


def sesgo(retornos) -> float:
    """Sesgo muestral (momentos poblacionales, como scipy.stats.skew con bias=True)."""
    r = _arreglo(retornos)
    d = r - r.mean()
    m2 = np.mean(d**2)
    return 0.0 if m2 == 0 else float(np.mean(d**3) / m2**1.5)


def curtosis(retornos) -> float:
    """Curtosis no excedente (normal = 3)."""
    r = _arreglo(retornos)
    d = r - r.mean()
    m2 = np.mean(d**2)
    return 3.0 if m2 == 0 else float(np.mean(d**4) / m2**2)


def sharpe_probabilistico(
    sharpe: float, sharpe_referencia: float, n_obs: int, sesgo: float = 0.0, curtosis: float = 3.0
) -> float:
    """PSR: probabilidad de que el Sharpe verdadero supere `sharpe_referencia` (ambos por periodo)."""
    if n_obs < 2:
        raise ValueError("n_obs debe ser >= 2")
    var = 1.0 - sesgo * sharpe + (curtosis - 1.0) / 4.0 * sharpe**2
    if var <= 0:
        raise ValueError("varianza del estimador no positiva: revisa sesgo/curtosis")
    z = (sharpe - sharpe_referencia) * math.sqrt(n_obs - 1) / math.sqrt(var)
    return _NORMAL.cdf(z)


def sharpe_maximo_esperado(n_intentos: float, varianza_sharpes: float) -> float:
    """E[max] de N Sharpes sin habilidad con varianza V (en las unidades de V). N <= 1 -> 0."""
    if varianza_sharpes < 0:
        raise ValueError("la varianza no puede ser negativa")
    if n_intentos <= 1:
        return 0.0
    g = EULER_MASCHERONI
    z1 = _NORMAL.inv_cdf(1.0 - 1.0 / n_intentos)
    z2 = _NORMAL.inv_cdf(1.0 - 1.0 / (n_intentos * math.e))
    return math.sqrt(varianza_sharpes) * ((1.0 - g) * z1 + g * z2)


def sharpe_deflactado(
    sharpe: float, n_obs: int, n_intentos: float, varianza_sharpes: float,
    sesgo: float = 0.0, curtosis: float = 3.0,
) -> float:
    """DSR = PSR con referencia igual al máximo esperado por suerte. Todo por periodo (no anualizado)."""
    sr0 = sharpe_maximo_esperado(n_intentos, varianza_sharpes)
    return sharpe_probabilistico(sharpe, sr0, n_obs, sesgo, curtosis)


def dsr_de_retornos(retornos, n_intentos: float, sharpes_intentos=None, varianza_sharpes: float | None = None) -> float:
    """DSR de una serie. La varianza sale de los Sharpes por periodo de todos los intentos, o se da directa."""
    r = _arreglo(retornos)
    if varianza_sharpes is None:
        if sharpes_intentos is None:
            # Sin dato de los intentos: varianza del estimador bajo la nula (1/T).
            varianza_sharpes = 1.0 / r.size
        else:
            s = np.asarray(sharpes_intentos, dtype=float)
            varianza_sharpes = float(np.var(s, ddof=1)) if s.size > 1 else 1.0 / r.size
    return sharpe_deflactado(sharpe_por_periodo(r), r.size, n_intentos, varianza_sharpes, sesgo(r), curtosis(r))


def sharpe_minimo_esperado(n_intentos: float, anios: float, varianza_sharpes_anual: float | None = None) -> float:
    """Sharpe ANUAL que se espera del mejor de N intentos solo por suerte (tabla de investigacion/14c).

    Por defecto V = 1/anios: varianza del Sharpe anual estimado con Sharpe real 0 y rendimientos iid normales.
    """
    if anios <= 0:
        raise ValueError("anios debe ser positivo")
    var = 1.0 / anios if varianza_sharpes_anual is None else varianza_sharpes_anual
    return sharpe_maximo_esperado(n_intentos, var)


def sharpe_minimo_para_dsr(
    n_intentos: float, anios: float, umbral: float = 0.5, periodos_por_anio: int = PERIODOS_POR_ANIO,
    sesgo: float = 0.0, curtosis: float = 3.0, varianza_sharpes_anual: float | None = None,
) -> float:
    """Sharpe ANUAL que haría falta para que el DSR supere `umbral` con N intentos y `anios` de datos."""
    if not 0 < umbral < 1:
        raise ValueError("umbral debe estar en (0, 1)")
    raiz = math.sqrt(periodos_por_anio)
    sr0 = sharpe_minimo_esperado(n_intentos, anios, varianza_sharpes_anual) / raiz
    n_obs = int(round(anios * periodos_por_anio))
    bajo, alto = sr0 - 1.0, sr0 + 1.0

    def psr(x: float) -> float:
        try:
            return sharpe_probabilistico(x, sr0, n_obs, sesgo, curtosis)
        except ValueError:
            return 0.0

    while psr(alto) < umbral and alto < 50:
        alto *= 2
    for _ in range(200):
        medio = (bajo + alto) / 2
        if psr(medio) < umbral:
            bajo = medio
        else:
            alto = medio
    return alto * raiz


def linea_sharpe_minimo(n_intentos: float, anios: float, umbral_dsr: float = 0.95) -> str:
    """Texto para todo reporte (PLAN fase 2): la vara que impone el número de intentos."""
    suerte = sharpe_minimo_esperado(n_intentos, anios)
    exigido = sharpe_minimo_para_dsr(n_intentos, anios, umbral_dsr)
    return (
        f"Con N = {n_intentos:g} intentos y {anios:g} años de datos, el mejor Sharpe anual esperado solo por suerte "
        f"es {suerte:.2f}; para DSR > {umbral_dsr:g} haría falta un Sharpe anual de al menos {exigido:.2f}."
    )
