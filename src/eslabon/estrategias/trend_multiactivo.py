"""C1 — Trend following multi-activo con ETFs (TSMOM con escalamiento a volatilidad objetivo).

Hipótesis y base: `docs/investigacion/04` §5 C1 (Moskowitz, Ooi y Pedersen 2012; crítica de Huang et al. 2020).
Versión **solo largos** (NORTE: sin cortos ni apalancamiento):

1. Señal por activo = fracción de lookbacks (3-12 meses) con rendimiento total positivo: 0, 1/3, 2/3 o 1.
2. Peso crudo = señal / volatilidad anual del activo (paridad de riesgo inversa a la vol).
3. Se escala el vector para que la volatilidad ex ante del portafolio (covarianza de `ventana_vol` sesiones) sea
   `vol_objetivo`, y se topa la exposición bruta en `exposicion_max` (1.0 = sin apalancamiento).

Nada se optimiza aquí: los valores por defecto son los de la literatura y la sensibilidad a la ventana se mide
corriendo todas las ventanas, cada una registrada como intento (D-019).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from eslabon.datos import VistaDatos

FAMILIA = "C1-trend-multiactivo"


@dataclass(frozen=True)
class ConfigTrend:
    lookbacks_meses: tuple[int, ...] = (3, 6, 12)
    vol_objetivo: float = 0.10
    ventana_vol: int = 60
    exposicion_max: float = 1.0
    sesiones_por_mes: int = 21
    universo: tuple[str, ...] | None = None  # None = todos los símbolos de la vista

    def __post_init__(self) -> None:
        object.__setattr__(self, "lookbacks_meses", tuple(sorted(set(int(x) for x in self.lookbacks_meses))))
        if not self.lookbacks_meses or any(not 3 <= x <= 12 for x in self.lookbacks_meses):
            raise ValueError("los lookbacks de C1 van de 3 a 12 meses")
        if not 0 < self.vol_objetivo <= 1:
            raise ValueError("vol_objetivo debe estar en (0, 1]")
        if not 0 < self.exposicion_max <= 1:
            raise ValueError("exposicion_max debe estar en (0, 1]: sin apalancamiento")
        if self.ventana_vol < 20:
            raise ValueError("ventana_vol debe ser >= 20 sesiones")
        if self.universo is not None:
            object.__setattr__(self, "universo", tuple(self.universo))

    def como_dict(self) -> dict:
        d = asdict(self)
        d["estrategia"] = FAMILIA
        return d

    @property
    def historia_minima(self) -> int:
        return max(max(self.lookbacks_meses) * self.sesiones_por_mes, self.ventana_vol) + 1


class TrendMultiactivo:
    """Estrategia invocable: `TrendMultiactivo(cfg)(vista) -> {simbolo: peso}`. Solo usa la vista."""

    familia = FAMILIA

    def __init__(self, config: ConfigTrend | None = None):
        self.config = config or ConfigTrend()

    def senales(self, vista: VistaDatos) -> pd.Series:
        cfg = self.config
        precios = vista.cierre if cfg.universo is None else vista.cierre.reindex(columns=list(cfg.universo))
        if len(precios) < cfg.historia_minima:
            return pd.Series(0.0, index=precios.columns)
        ultimo = precios.iloc[-1]
        votos = pd.Series(0.0, index=precios.columns)
        validos = ultimo.notna()
        for meses in cfg.lookbacks_meses:
            pasado = precios.iloc[-1 - meses * cfg.sesiones_por_mes]
            validos &= pasado.notna()
            votos += (ultimo / pasado - 1 > 0).astype(float)
        return (votos / len(cfg.lookbacks_meses)).where(validos, 0.0)

    def __call__(self, vista: VistaDatos) -> dict[str, float]:
        cfg = self.config
        s = self.senales(vista)
        positivos = s[s > 0].index
        if len(positivos) == 0:
            return {}
        rend = vista.cierre[positivos].iloc[-cfg.ventana_vol - 1:].pct_change(fill_method=None).iloc[1:]
        rend = rend.dropna(axis=1, how="any")
        sigma = rend.std(ddof=1) * math.sqrt(252)
        sigma = sigma[sigma > 0]
        if sigma.empty:
            return {}
        crudo = s[sigma.index] / sigma
        cov = rend[sigma.index].cov().to_numpy() * 252
        w = crudo.to_numpy()
        vol_p = float(np.sqrt(w @ cov @ w))
        if not vol_p > 0:
            return {}
        w = w * cfg.vol_objetivo / vol_p
        bruto = w.sum()
        if bruto > cfg.exposicion_max:
            w = w * cfg.exposicion_max / bruto
        return {sim: float(x) for sim, x in zip(sigma.index, w) if x > 0}
