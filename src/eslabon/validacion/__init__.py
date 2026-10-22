"""Validación honesta (F6): particiones sin fuga, Sharpe/PSR/DSR, PBO y registro de intentos."""

from .metricas import (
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
from .particiones import CPCV, ResultadoCPCV, purgar_y_embargar, purged_kfold, walk_forward
from .pbo import ResultadoPBO, pbo_cscv
from .registro import RegistroIntentos, hash_configuracion

__all__ = [
    "CPCV",
    "RegistroIntentos",
    "ResultadoCPCV",
    "ResultadoPBO",
    "curtosis",
    "dsr_de_retornos",
    "hash_configuracion",
    "linea_sharpe_minimo",
    "pbo_cscv",
    "purgar_y_embargar",
    "purged_kfold",
    "sesgo",
    "sharpe_anualizado",
    "sharpe_deflactado",
    "sharpe_maximo_esperado",
    "sharpe_minimo_esperado",
    "sharpe_minimo_para_dsr",
    "sharpe_por_periodo",
    "sharpe_probabilistico",
    "walk_forward",
]
