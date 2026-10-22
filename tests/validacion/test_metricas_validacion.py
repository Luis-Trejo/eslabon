"""Sharpe, PSR, DSR y Sharpe mínimo por número de intentos, con respuestas conocidas."""

from __future__ import annotations

import math

import numpy as np
import pytest

from eslabon.validacion import (
    curtosis,
    dsr_de_retornos,
    linea_sharpe_minimo,
    sesgo,
    sharpe_anualizado,
    sharpe_deflactado,
    sharpe_maximo_esperado,
    sharpe_minimo_esperado,
    sharpe_minimo_para_dsr,
    sharpe_por_periodo,
    sharpe_probabilistico,
)


def test_sharpe_de_serie_conocida():
    r = np.array([0.02, 0.0] * 50)  # media 0.01, desv (ddof=1) = 0.01 * sqrt(100/99)
    esperado = 0.01 / (0.01 * math.sqrt(100 / 99))
    assert sharpe_por_periodo(r) == pytest.approx(esperado)
    assert sharpe_anualizado(r, 252) == pytest.approx(esperado * math.sqrt(252))
    assert sharpe_por_periodo(np.ones(10)) == 0.0


def test_sesgo_y_curtosis():
    rng = np.random.default_rng(1)
    normal = rng.normal(size=400_000)
    assert sesgo(normal) == pytest.approx(0.0, abs=0.02)
    assert curtosis(normal) == pytest.approx(3.0, abs=0.05)
    expo = rng.exponential(size=400_000)  # sesgo 2, curtosis 9
    assert sesgo(expo) == pytest.approx(2.0, abs=0.08)
    assert curtosis(expo) == pytest.approx(9.0, abs=0.6)


def test_psr_propiedades_basicas():
    assert sharpe_probabilistico(0.1, 0.1, 500) == pytest.approx(0.5)
    assert sharpe_probabilistico(0.1, 0.0, 1000) > sharpe_probabilistico(0.1, 0.0, 100)
    # colas gordas y sesgo negativo bajan la confianza
    assert sharpe_probabilistico(0.1, 0.0, 500, sesgo=-2, curtosis=10) < sharpe_probabilistico(0.1, 0.0, 500)
    with pytest.raises(ValueError):
        sharpe_probabilistico(0.1, 0.0, 1)


def test_psr_calibrado_bajo_la_nula_monte_carlo():
    """Con Sharpe real 0, P(PSR > 0.95) debe ser ~5 % (respuesta conocida)."""
    rng = np.random.default_rng(7)
    sims = rng.normal(0, 0.01, size=(4000, 252))
    psr = np.array([sharpe_probabilistico(sharpe_por_periodo(s), 0.0, 252) for s in sims])
    assert np.mean(psr > 0.95) == pytest.approx(0.05, abs=0.015)


def test_maximo_esperado_contra_monte_carlo():
    """E[max Sharpe] de 50 estrategias sin habilidad en 3 años ~ la fórmula (Bailey-López de Prado 2014)."""
    rng = np.random.default_rng(11)
    maximos = [
        max(sharpe_anualizado(s) for s in rng.normal(0, 0.01, size=(50, 756))) for _ in range(300)
    ]
    assert np.mean(maximos) == pytest.approx(sharpe_minimo_esperado(50, 3), rel=0.05)


# Tabla de docs/investigacion/14c-bucle-cuant-multiagente.md §A.2 (N intentos, 3 años, 10 años).
TABLA_14C = [(5, 0.69, 0.38), (10, 0.91, 0.50), (25, 1.15, 0.63), (50, 1.31, 0.72), (100, 1.46, 0.80),
             (200, 1.60, 0.87), (1000, 1.88, 1.03)]


@pytest.mark.parametrize("n, tres, diez", TABLA_14C)
def test_reproduce_tabla_14c(n, tres, diez):
    assert sharpe_minimo_esperado(n, 3) == pytest.approx(tres, abs=0.006)
    assert sharpe_minimo_esperado(n, 10) == pytest.approx(diez, abs=0.006)


def test_ejemplo_numerico_bailey_lopez_de_prado_2014():
    """Ejemplo numérico de Bailey y López de Prado, "The Deflated Sharpe Ratio", JPM 40(5), 2014.

    Entradas: N = 100 intentos, V[SR] = 1/2 (anual), T = 1,250 días, SR anual = 2.5, sesgo -3, curtosis 10;
    resultado reportado SR0 ~ 0.1132 (diario) y DSR ~ 0.9004.
    NO VERIFICADO contra el PDF en esta sesión (no se pudo extraer el texto): valores tomados de memoria del artículo;
    coinciden con nuestro cálculo y con la fórmula publicada. Verificar al tener el texto del artículo a mano.
    """
    raiz = math.sqrt(250)
    sr0 = sharpe_maximo_esperado(100, 0.5) / raiz
    assert sr0 == pytest.approx(0.1132, abs=5e-4)
    dsr = sharpe_deflactado(2.5 / raiz, 1250, 100, 0.5 / 250, sesgo=-3, curtosis=10)
    assert dsr == pytest.approx(0.9004, abs=0.001)


def test_ruido_puro_da_dsr_bajo_aunque_el_mejor_parezca_bueno():
    rng = np.random.default_rng(3)
    intentos = rng.normal(0, 0.01, size=(100, 756))
    sharpes = np.array([sharpe_por_periodo(s) for s in intentos])
    mejor = intentos[np.argmax(sharpes)]
    assert sharpe_probabilistico(sharpe_por_periodo(mejor), 0.0, 756) > 0.95  # ingenuo: "significativo"
    assert dsr_de_retornos(mejor, n_intentos=100, sharpes_intentos=sharpes) < 0.5  # deflactado: no


def test_senal_fuerte_da_dsr_alto():
    rng = np.random.default_rng(5)
    r = rng.normal(0.0015, 0.01, size=1000)  # Sharpe anual ~2.4
    assert dsr_de_retornos(r, n_intentos=10) > 0.95


def test_sharpe_minimo_para_dsr():
    assert sharpe_minimo_para_dsr(50, 3, umbral=0.5) == pytest.approx(sharpe_minimo_esperado(50, 3), abs=1e-6)
    exigido = sharpe_minimo_para_dsr(50, 3, umbral=0.95)
    # REVISION-INDEPENDIENTE hallazgo 5: con N = 50 y 3 años, DSR > 0.95 pide Sharpes ~2+
    assert 2.0 < exigido < 2.5
    assert sharpe_minimo_para_dsr(50, 10, umbral=0.95) < exigido
    assert sharpe_maximo_esperado(1, 1.0) == 0.0


def test_linea_para_reportes():
    texto = linea_sharpe_minimo(50, 3)
    assert "N = 50" in texto and "1.31" in texto and "DSR > 0.95" in texto
