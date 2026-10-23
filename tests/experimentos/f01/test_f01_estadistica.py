import math

import numpy as np
import pytest

from eslabon.experimentos.f01.estadistica import (
    beta_incompleta_regularizada, bootstrap_bloques, normal_cdf, ols_hac, t_cdf,
)


@pytest.mark.parametrize("t,gl,esperado", [
    (1.812461, 10, 0.95),     # tabla t: t_{0.95,10}
    (2.228139, 10, 0.975),
    (1.674116, 53, 0.95),
    (2.0, 10, 0.963306),
    (0.0, 7, 0.5),
    (-1.812461, 10, 0.05),
    (12.7062, 1, 0.975),
])
def test_t_cdf_contra_tablas(t, gl, esperado):
    assert t_cdf(t, gl) == pytest.approx(esperado, abs=2e-6)


def test_t_cdf_tiende_a_normal():
    assert t_cdf(1.959964, 1e7) == pytest.approx(0.975, abs=1e-6)
    assert normal_cdf(1.959964) == pytest.approx(0.975, abs=1e-6)


def test_beta_incompleta_casos_cerrados():
    # I_x(1, 1) = x ; I_x(a, 1) = x^a
    assert beta_incompleta_regularizada(1, 1, 0.3) == pytest.approx(0.3)
    assert beta_incompleta_regularizada(2.5, 1, 0.4) == pytest.approx(0.4 ** 2.5)


def _hac_a_mano(y, X, L):
    n, k = X.shape
    b = np.linalg.solve(X.T @ X, X.T @ y)
    e = y - X @ b
    S = np.zeros((k, k))
    for t in range(n):
        S += e[t] ** 2 * np.outer(X[t], X[t])
    for lag in range(1, L + 1):
        w = 1 - lag / (L + 1)
        for t in range(lag, n):
            S += w * e[t] * e[t - lag] * (np.outer(X[t], X[t - lag]) + np.outer(X[t - lag], X[t]))
    A = np.linalg.inv(X.T @ X)
    return b, np.sqrt(np.diag(A @ S @ A * n / (n - k)))


def test_ols_hac_coincide_con_calculo_a_mano():
    rng = np.random.default_rng(1)
    n = 60
    X = np.column_stack([np.ones(n), rng.normal(size=n), rng.normal(size=n)])
    u = rng.normal(size=n + 1)
    y = X @ np.array([0.1, 0.5, -0.2]) + u[1:] + 0.6 * u[:-1]  # MA(1)
    r = ols_hac(y, X, rezagos=1)
    b, se = _hac_a_mano(y, X, 1)
    np.testing.assert_allclose(r.coef, b, rtol=1e-10)
    np.testing.assert_allclose(r.se, se, rtol=1e-10)
    assert r.p_unilateral_mayor(1) == pytest.approx(1 - t_cdf(r.coef[1] / r.se[1], n - 3))


def test_ols_hac_rezago_0_es_white():
    rng = np.random.default_rng(2)
    X = np.column_stack([np.ones(40), rng.normal(size=40)])
    y = 1 + 2 * X[:, 1] + rng.normal(size=40)
    r = ols_hac(y, X, rezagos=0, correccion=False)
    e = y - X @ r.coef
    A = np.linalg.inv(X.T @ X)
    white = A @ (X.T * e ** 2) @ X @ A
    np.testing.assert_allclose(r.se, np.sqrt(np.diag(white)))


def test_bootstrap_bloques_reproducible_y_centrado():
    rng_d = np.random.default_rng(3)
    n = 57
    X = np.column_stack([np.ones(n), rng_d.normal(size=n), rng_d.normal(size=n)])
    y = X @ np.array([0.0, 0.03, 0.0]) + 0.01 * rng_d.normal(size=n)
    a = bootstrap_bloques(y, X, 3, 500, np.random.default_rng(7))
    b = bootstrap_bloques(y, X, 3, 500, np.random.default_rng(7))
    np.testing.assert_array_equal(a, b)
    assert abs(np.median(a) - 0.03) < 0.005
    assert math.isfinite(a.std())
