"""Particiones para validación sin fuga: walk-forward, purged K-fold con embargo y CPCV (López de Prado, AFML cap. 7 y 12).

Trabajan con posiciones 0..n-1 de una serie ordenada en el tiempo. La etiqueta de la observación i usa información
hasta i + horizonte (p. ej. retorno a 5 días -> horizonte 5). Purga: se quitan del entrenamiento las observaciones
cuya etiqueta se traslapa con la de alguna de prueba. Embargo: además se quitan las `embargo` observaciones que
siguen a cada bloque de prueba.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from typing import Callable, Iterator

import numpy as np

from .metricas import PERIODOS_POR_ANIO, sharpe_anualizado


def _bloques_contiguos(idx: np.ndarray) -> list[tuple[int, int]]:
    if idx.size == 0:
        return []
    cortes = np.where(np.diff(idx) != 1)[0]
    inicios = np.r_[idx[0], idx[cortes + 1]]
    fines = np.r_[idx[cortes], idx[-1]]
    return list(zip(inicios.tolist(), fines.tolist()))


def purgar_y_embargar(
    n_obs: int, entrenamiento: np.ndarray, prueba: np.ndarray, horizonte: int = 0, embargo: int = 0
) -> np.ndarray:
    """Quita del entrenamiento lo que se traslapa con la prueba (purga) y lo que la sigue de inmediato (embargo)."""
    if horizonte < 0 or embargo < 0:
        raise ValueError("horizonte y embargo deben ser >= 0")
    prohibido = np.zeros(n_obs, dtype=bool)
    for a, b in _bloques_contiguos(np.sort(prueba)):
        fin_etiqueta = min(b + horizonte, n_obs - 1)
        prohibido[max(0, a - horizonte): min(n_obs, fin_etiqueta + embargo + 1)] = True
    entrenamiento = np.asarray(entrenamiento)
    return entrenamiento[~prohibido[entrenamiento]]


def walk_forward(
    n_obs: int, n_entrenamiento: int, n_prueba: int, paso: int | None = None,
    expandible: bool = True, horizonte: int = 0, embargo: int = 0,
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Ventanas hacia adelante. `expandible=True` acumula desde el inicio; si no, ventana deslizante de tamaño fijo."""
    if min(n_entrenamiento, n_prueba) <= 0:
        raise ValueError("n_entrenamiento y n_prueba deben ser positivos")
    paso = paso or n_prueba
    inicio_prueba = n_entrenamiento
    while inicio_prueba < n_obs:
        prueba = np.arange(inicio_prueba, min(inicio_prueba + n_prueba, n_obs))
        desde = 0 if expandible else inicio_prueba - n_entrenamiento
        entrenamiento = np.arange(desde, inicio_prueba)
        entrenamiento = purgar_y_embargar(n_obs, entrenamiento, prueba, horizonte, embargo)
        yield entrenamiento, prueba
        inicio_prueba += paso


def grupos_contiguos(n_obs: int, n_grupos: int) -> list[np.ndarray]:
    if not 2 <= n_grupos <= n_obs:
        raise ValueError("n_grupos debe estar entre 2 y n_obs")
    return [g.astype(int) for g in np.array_split(np.arange(n_obs), n_grupos)]


def purged_kfold(
    n_obs: int, n_pliegues: int = 5, horizonte: int = 0, embargo: int = 0
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """K-fold sin barajar, con purga y embargo (AFML 7.4)."""
    todos = np.arange(n_obs)
    for prueba in grupos_contiguos(n_obs, n_pliegues):
        entrenamiento = np.setdiff1d(todos, prueba)
        yield purgar_y_embargar(n_obs, entrenamiento, prueba, horizonte, embargo), prueba


@dataclass
class ResultadoCPCV:
    sharpes: np.ndarray  # Sharpe anualizado de cada trayectoria
    trayectorias: list[np.ndarray] = field(repr=False)  # rendimientos fuera de muestra de cada trayectoria
    n_divisiones: int = 0

    def resumen(self) -> dict[str, float]:
        s = self.sharpes
        return {"trayectorias": float(s.size), "media": float(s.mean()), "mediana": float(np.median(s)),
                "desv": float(s.std(ddof=1)) if s.size > 1 else 0.0,
                "p05": float(np.quantile(s, 0.05)), "fraccion_negativa": float(np.mean(s < 0))}


class CPCV:
    """Combinatorial purged cross-validation: N grupos, k de prueba -> C(N, k) divisiones y k/N*C(N, k) trayectorias."""

    def __init__(self, n_obs: int, n_grupos: int = 6, k_prueba: int = 2, horizonte: int = 0, embargo: int = 0):
        if not 1 <= k_prueba < n_grupos:
            raise ValueError("k_prueba debe estar entre 1 y n_grupos - 1")
        self.n_obs, self.n_grupos, self.k = n_obs, n_grupos, k_prueba
        self.horizonte, self.embargo = horizonte, embargo
        self.grupos = grupos_contiguos(n_obs, n_grupos)
        self.combinaciones = list(itertools.combinations(range(n_grupos), k_prueba))

    @property
    def n_trayectorias(self) -> int:
        return math.comb(self.n_grupos, self.k) * self.k // self.n_grupos

    def divisiones(self) -> Iterator[tuple[int, np.ndarray, tuple[int, ...]]]:
        """(id, índices de entrenamiento purgados, grupos de prueba)."""
        todos = np.arange(self.n_obs)
        for i, combo in enumerate(self.combinaciones):
            prueba = np.concatenate([self.grupos[g] for g in combo])
            entrenamiento = purgar_y_embargar(self.n_obs, np.setdiff1d(todos, prueba), prueba,
                                              self.horizonte, self.embargo)
            yield i, entrenamiento, combo

    def asignacion_trayectorias(self) -> list[list[tuple[int, int]]]:
        """Para cada trayectoria, la lista (división, grupo) que cubre los N grupos en orden."""
        usados = {g: [i for i, c in enumerate(self.combinaciones) if g in c] for g in range(self.n_grupos)}
        return [[(usados[g][p], g) for g in range(self.n_grupos)] for p in range(self.n_trayectorias)]

    def evaluar(
        self, estrategia: Callable[[np.ndarray, np.ndarray], np.ndarray],
        periodos_por_anio: int = PERIODOS_POR_ANIO,
    ) -> ResultadoCPCV:
        """`estrategia(entrenamiento, prueba)` ajusta con `entrenamiento` y devuelve rendimientos alineados a `prueba`."""
        salida: dict[tuple[int, int], np.ndarray] = {}
        for i, entrenamiento, combo in self.divisiones():
            prueba = np.concatenate([self.grupos[g] for g in combo])
            r = np.asarray(estrategia(entrenamiento, prueba), dtype=float)
            if r.shape != prueba.shape:
                raise ValueError(f"la estrategia devolvió {r.shape}, se esperaba {prueba.shape}")
            pos = 0
            for g in combo:
                tam = self.grupos[g].size
                salida[(i, g)] = r[pos:pos + tam]
                pos += tam
        trayectorias = [np.concatenate([salida[c] for c in camino]) for camino in self.asignacion_trayectorias()]
        sharpes = np.array([sharpe_anualizado(t, periodos_por_anio) for t in trayectorias])
        return ResultadoCPCV(sharpes=sharpes, trayectorias=trayectorias, n_divisiones=len(self.combinaciones))
