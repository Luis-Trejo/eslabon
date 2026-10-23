"""Estadística mínima para F01 sin scipy ni statsmodels (no están en .venv): MCO con errores HAC de Newey-West,
distribución t de Student y bootstrap por bloques móviles.

- `ols_hac`: MCO con matriz de covarianza HAC (núcleo de Bartlett, `rezagos` dados) y corrección de muestra pequeña
  n/(n-k) (la misma que aplica statsmodels con `cov_type="HAC"` y `use_correction=True`).
- `t_cdf`: CDF de la t de Student vía la beta incompleta regularizada (fracción continua de Lentz, Numerical Recipes
  §6.4). Probada contra valores de tablas en tests/experimentos/f01/test_f01_estadistica.py.
- `bootstrap_bloques`: bootstrap de bloques móviles (Künsch 1989) sobre eventos consecutivos.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


def _betacf(a: float, b: float, x: float, max_iter: int = 300, eps: float = 3e-16) -> float:
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            return h
    raise RuntimeError("betacf no convergió")


def beta_incompleta_regularizada(a: float, b: float, x: float) -> float:
    if not 0.0 <= x <= 1.0:
        raise ValueError("x fuera de [0, 1]")
    if x in (0.0, 1.0):
        return x
    ln = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(ln) * _betacf(a, b, x) / a
    return 1.0 - math.exp(ln) * _betacf(b, a, 1.0 - x) / b


def t_cdf(t: float, gl: float) -> float:
    """P(T <= t) con T ~ t de Student con `gl` grados de libertad."""
    if gl <= 0:
        raise ValueError("gl debe ser positivo")
    x = gl / (gl + t * t)
    cola = 0.5 * beta_incompleta_regularizada(gl / 2.0, 0.5, x)
    return 1.0 - cola if t >= 0 else cola


def normal_cdf(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


@dataclass(frozen=True)
class ResultadoMCO:
    coef: np.ndarray
    se: np.ndarray
    n: int
    k: int

    @property
    def t(self) -> np.ndarray:
        return self.coef / self.se

    def p_unilateral_mayor(self, j: int) -> float:
        """p de H0: coef_j <= 0 contra H1: coef_j > 0, con t de Student de n-k grados de libertad."""
        return 1.0 - t_cdf(float(self.t[j]), self.n - self.k)

    def p_unilateral_mayor_normal(self, j: int) -> float:
        return 1.0 - normal_cdf(float(self.t[j]))


def ols_hac(y, X, rezagos: int = 1, correccion: bool = True) -> ResultadoMCO:
    """MCO de y sobre X (X ya incluye la constante). Covarianza Newey-West con núcleo de Bartlett.

    Las observaciones deben venir en orden temporal (los rezagos son entre filas consecutivas)."""
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    n, k = X.shape
    if n <= k:
        raise ValueError("muy pocas observaciones")
    xtx_inv = np.linalg.inv(X.T @ X)
    coef = xtx_inv @ X.T @ y
    e = y - X @ coef
    u = X * e[:, None]
    S = u.T @ u
    for L in range(1, rezagos + 1):
        w = 1.0 - L / (rezagos + 1.0)
        G = u[L:].T @ u[:-L]
        S += w * (G + G.T)
    cov = xtx_inv @ S @ xtx_inv
    if correccion:
        cov *= n / (n - k)
    return ResultadoMCO(coef=coef, se=np.sqrt(np.diag(cov)), n=n, k=k)


def bootstrap_bloques(y, X, bloque: int, repeticiones: int, rng: np.random.Generator, j: int = 1) -> np.ndarray:
    """Distribución bootstrap del coeficiente j con bloques móviles de `bloque` observaciones consecutivas."""
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    n = len(y)
    inicios_posibles = n - bloque + 1
    n_bloques = math.ceil(n / bloque)
    out = np.empty(repeticiones)
    for r in range(repeticiones):
        inicios = rng.integers(0, inicios_posibles, size=n_bloques)
        idx = (inicios[:, None] + np.arange(bloque)[None, :]).ravel()[:n]
        Xb, yb = X[idx], y[idx]
        coef, *_ = np.linalg.lstsq(Xb, yb, rcond=None)
        out[r] = coef[j]
    return out
