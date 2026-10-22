"""Probabilidad de sobreajuste del backtest (PBO) con CSCV (Bailey, Borwein, López de Prado y Zhu, 2017).

Se parte la matriz de rendimientos (T x N configuraciones) en S bloques; para cada combinación de S/2 bloques como
dentro de muestra se elige la mejor configuración y se mide su rango fuera de muestra. PBO = proporción de
combinaciones en que la elegida queda en la mitad inferior fuera de muestra (logit <= 0).
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd


def _sharpe_columnas(m: np.ndarray) -> np.ndarray:
    sd = m.std(axis=0, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(sd > 0, m.mean(axis=0) / sd, 0.0)
    return s


@dataclass
class ResultadoPBO:
    pbo: float
    logits: np.ndarray = field(repr=False)
    rendimiento_dentro: np.ndarray = field(repr=False)  # métrica IS de la elegida en cada combinación
    rendimiento_fuera: np.ndarray = field(repr=False)  # métrica OOS de la elegida
    prob_perdida_fuera: float = 0.0  # proporción de combinaciones con métrica OOS < 0
    pendiente_degradacion: float = 0.0  # regresión OOS ~ IS (negativa = sobreajuste fuerte)
    n_combinaciones: int = 0


def pbo_cscv(
    rendimientos: pd.DataFrame | np.ndarray,
    n_bloques: int = 16,
    metrica: Callable[[np.ndarray], np.ndarray] = _sharpe_columnas,
) -> ResultadoPBO:
    """`rendimientos`: filas = periodos, columnas = configuraciones probadas (N >= 2). `n_bloques` par."""
    m = np.asarray(rendimientos, dtype=float)
    if m.ndim != 2 or m.shape[1] < 2:
        raise ValueError("se necesita una matriz T x N con N >= 2 configuraciones")
    if n_bloques % 2 or n_bloques < 2:
        raise ValueError("n_bloques debe ser par y >= 2")
    if m.shape[0] < 2 * n_bloques:
        raise ValueError("muy pocas filas para el número de bloques")
    if not np.all(np.isfinite(m)):
        raise ValueError("la matriz tiene valores no finitos")
    t = m.shape[0] - m.shape[0] % n_bloques  # bloques del mismo tamaño (se descarta el sobrante del inicio)
    m = m[m.shape[0] - t:]
    bloques = np.split(np.arange(t), n_bloques)
    n = m.shape[1]
    logits, dentro, fuera = [], [], []
    for combo in itertools.combinations(range(n_bloques), n_bloques // 2):
        idx_in = np.concatenate([bloques[i] for i in combo])
        idx_out = np.concatenate([bloques[i] for i in range(n_bloques) if i not in combo])
        r_in, r_out = metrica(m[idx_in]), metrica(m[idx_out])
        mejor = int(np.argmax(r_in))
        # rango relativo OOS en (0, 1): 1 = la mejor fuera de muestra (empates con rango promedio)
        valor = r_out[mejor]
        rango = np.sum(r_out < valor) + (np.sum(r_out == valor) + 1) / 2
        omega = rango / (n + 1)
        logits.append(np.log(omega / (1 - omega)))
        dentro.append(r_in[mejor])
        fuera.append(r_out[mejor])
    logits_a, dentro_a, fuera_a = np.array(logits), np.array(dentro), np.array(fuera)
    pendiente = float(np.polyfit(dentro_a, fuera_a, 1)[0]) if np.ptp(dentro_a) > 0 else 0.0
    return ResultadoPBO(
        pbo=float(np.mean(logits_a <= 0)), logits=logits_a, rendimiento_dentro=dentro_a,
        rendimiento_fuera=fuera_a, prob_perdida_fuera=float(np.mean(fuera_a < 0)),
        pendiente_degradacion=pendiente, n_combinaciones=len(logits),
    )
