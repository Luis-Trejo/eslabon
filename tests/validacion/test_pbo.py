"""PBO con CSCV: ruido -> ~0.5, una configuración realmente buena -> ~0, sobreajuste construido -> ~1."""

from __future__ import annotations

import numpy as np
import pytest

from eslabon.validacion import pbo_cscv


def test_ruido_puro_pbo_alto():
    rng = np.random.default_rng(21)
    res = pbo_cscv(rng.normal(0, 0.01, size=(1000, 50)), n_bloques=10)
    assert res.n_combinaciones == 252
    assert 0.3 < res.pbo < 0.75  # sin habilidad, elegir la mejor es una moneda al aire (~0.5)


def test_una_configuracion_con_senal_fuerte_pbo_bajo():
    rng = np.random.default_rng(22)
    m = rng.normal(0, 0.01, size=(1000, 30))
    m[:, 7] += 0.003  # Sharpe anual ~4.8
    res = pbo_cscv(m, n_bloques=10)
    assert res.pbo < 0.05
    assert res.prob_perdida_fuera < 0.05


def test_sobreajuste_construido_pbo_casi_uno():
    """Cada configuración gana en unos bloques y pierde lo mismo en el resto: lo mejor IS es lo peor OOS."""
    rng = np.random.default_rng(23)
    n_bloques, tam, n_conf = 10, 50, 20
    medias = rng.normal(0, 0.004, size=(n_bloques, n_conf))
    medias -= medias.mean(axis=0)  # suma cero por configuración
    m = np.repeat(medias, tam, axis=0) + rng.normal(0, 1e-4, size=(n_bloques * tam, n_conf))
    res = pbo_cscv(m, n_bloques=n_bloques)
    assert res.pbo > 0.9
    assert res.pendiente_degradacion < 0


def test_validaciones_pbo():
    with pytest.raises(ValueError):
        pbo_cscv(np.zeros((100, 1)))
    with pytest.raises(ValueError):
        pbo_cscv(np.zeros((100, 5)), n_bloques=5)
    with pytest.raises(ValueError):
        pbo_cscv(np.full((100, 5), np.nan), n_bloques=4)
