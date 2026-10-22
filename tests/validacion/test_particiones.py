"""Walk-forward, purged K-fold con embargo y CPCV: sin fuga y con la geometría esperada."""

from __future__ import annotations

import math

import numpy as np
import pytest

from eslabon.validacion import CPCV, purgar_y_embargar, purged_kfold, walk_forward


def _sin_traslape(entrenamiento, prueba, horizonte):
    """Ninguna etiqueta de entrenamiento [i, i+h] toca una etiqueta de prueba [j, j+h]."""
    tr =np.asarray(entrenamiento)[:, None]
    te = np.asarray(prueba)[None, :]
    return not np.any((tr <= te + horizonte) & (te <= tr + horizonte))


def test_walk_forward_expandible():
    divisiones = list(walk_forward(100, n_entrenamiento=40, n_prueba=20))
    assert len(divisiones) == 3
    for k, (tr, te) in enumerate(divisiones):
        assert tr[0] == 0 and tr[-1] == te[0] - 1
        assert te[0] == 40 + 20 * k
    pruebas = np.concatenate([te for _, te in divisiones])
    assert np.array_equal(pruebas, np.arange(40, 100))


def test_walk_forward_deslizante_con_purga():
    for tr, te in walk_forward(100, n_entrenamiento=30, n_prueba=10, expandible=False, horizonte=5):
        assert tr.size == 25  # 30 menos las 5 cuya etiqueta cae en la prueba
        assert tr.max() <= te.min() - 6
        assert _sin_traslape(tr, te, 5)


def test_purged_kfold_purga_y_embargo():
    n, h, emb = 200, 3, 4
    pruebas = []
    for tr, te in purged_kfold(n, 5, horizonte=h, embargo=emb):
        pruebas.append(te)
        assert _sin_traslape(tr, te, h)
        assert np.intersect1d(tr, te).size == 0
        # embargo: nada de entrenamiento justo después del bloque de prueba (fin de etiqueta + embargo)
        fin = min(te.max() + h, n - 1)
        assert not np.any((tr > te.max()) & (tr <= fin + emb))
        # antes de la prueba solo se purga el horizonte
        if te.min() > 0:
            assert te.min() - h - 1 in tr
    assert np.array_equal(np.sort(np.concatenate(pruebas)), np.arange(n))


def test_purgar_con_prueba_no_contigua():
    tr = purgar_y_embargar(30, np.arange(30), np.r_[5:10, 20:25], horizonte=2, embargo=1)
    assert not np.isin(np.r_[3:13, 18:28], tr).any()
    assert np.isin([2, 13, 17, 28], tr).all()


def test_cpcv_geometria_y_cobertura():
    cv = CPCV(120, n_grupos=6, k_prueba=2, horizonte=2, embargo=1)
    assert len(cv.combinaciones) == 15 and cv.n_trayectorias == 5
    for _, tr, combo in cv.divisiones():
        te = np.concatenate([cv.grupos[g] for g in combo])
        assert _sin_traslape(tr, te, 2)
    # Estrategia que devuelve el índice: cada trayectoria debe cubrir 0..n-1 exactamente una vez, en orden.
    res = cv.evaluar(lambda tr, te: te.astype(float))
    assert len(res.trayectorias) == 5 and res.n_divisiones == 15
    for t in res.trayectorias:
        assert np.array_equal(t, np.arange(120))


def test_cpcv_distribucion_de_sharpe():
    rng = np.random.default_rng(9)
    n = 1500
    senal = rng.normal(0.001, 0.01, n)
    ruido = rng.normal(0.0, 0.01, n)
    cv = CPCV(n, n_grupos=8, k_prueba=2, horizonte=1, embargo=5)
    con_senal = cv.evaluar(lambda tr, te: senal[te])
    sin_senal = cv.evaluar(lambda tr, te: ruido[te])
    assert con_senal.sharpes.size == math.comb(8, 2) * 2 // 8
    assert (con_senal.sharpes > 0).all()
    assert abs(sin_senal.sharpes.mean()) < 1.0
    assert set(con_senal.resumen()) >= {"media", "p05", "fraccion_negativa"}


def test_cpcv_entrena_sin_ver_la_prueba():
    """Una 'estrategia' que aprende la media del entrenamiento no puede usar datos de prueba."""
    n = 300
    vistos = []

    def estrategia(tr, te):
        vistos.append((tr, te))
        return np.zeros(te.size)

    CPCV(n, 6, 2, horizonte=3, embargo=2).evaluar(estrategia)
    for tr, te in vistos:
        assert np.intersect1d(tr, te).size == 0


def test_validaciones():
    with pytest.raises(ValueError):
        CPCV(100, 6, 6)
    with pytest.raises(ValueError):
        list(walk_forward(100, 0, 10))
    with pytest.raises(ValueError):
        CPCV(100, 6, 2).evaluar(lambda tr, te: np.zeros(3))
