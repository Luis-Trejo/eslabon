"""Estrategias: funciones/objetos `vista -> pesos objetivo` (nunca ven datos posteriores a la fecha de decisión)."""

from .trend_multiactivo import FAMILIA as FAMILIA_C1
from .trend_multiactivo import ConfigTrend, TrendMultiactivo

__all__ = ["FAMILIA_C1", "ConfigTrend", "TrendMultiactivo"]
