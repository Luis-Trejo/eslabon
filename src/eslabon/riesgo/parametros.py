"""Parámetros del gestor de riesgo (valores iniciales de ARQUITECTURA.md §7 y ARQUITECTURA-NUBE.md §7.1)."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, Mapping

_CONJUNTOS = {"tipos_permitidos", "lista_blanca", "lista_negra"}


@dataclass(frozen=True)
class ParametrosRiesgo:
    """Todos los topes son fracciones del capital (0.25 = 25 %)."""

    # Pérdidas (disparan el kill switch lógico: no se opera)
    perdida_diaria_max: float = 0.02
    drawdown_max: float = 0.10
    perdida_total_max: float = 0.15
    # Tamaño y exposición
    tope_posicion_etf: float = 0.20
    tope_posicion_accion: float = 0.05
    exposicion_bruta_max: float = 1.0
    # Concentración
    topes_tema: Mapping[str, float] = field(default_factory=lambda: {"cadena_ia": 0.60})
    topes_tema_burbuja: Mapping[str, float] = field(default_factory=lambda: {"cadena_ia": 0.30})
    tope_capa: float = 0.25
    topes_capa_especificos: Mapping[str, float] = field(default_factory=dict)
    # Correlación (matriz de covarianza provista; ventana de 60 días la decide quien la calcula)
    benchmark_correlacion: str = "SMH"
    tope_correlacion_portafolio: float | None = 0.85
    umbral_correlacion_pareja: float = 0.90
    tope_suma_pareja: float = 0.30
    exigir_matriz_correlacion: bool = True
    # Instrumentos
    tipos_permitidos: frozenset[str] = frozenset({"etf", "accion"})
    lista_blanca: frozenset[str] | None = None  # None = todo el catálogo
    lista_negra: frozenset[str] = frozenset()
    listas_negras: Mapping[str, frozenset[str]] = field(default_factory=lambda: {"NS-CMIC": frozenset()})
    # Operación
    max_sesiones_antiguedad: int = 1
    max_ordenes_dia: int = 20
    faltantes_como_cero: bool = True
    decimales_fraccion: int = 6
    valor_minimo_orden: float = 1.0

    def __post_init__(self) -> None:
        fracciones = {
            "perdida_diaria_max": self.perdida_diaria_max,
            "drawdown_max": self.drawdown_max,
            "perdida_total_max": self.perdida_total_max,
            "tope_posicion_etf": self.tope_posicion_etf,
            "tope_posicion_accion": self.tope_posicion_accion,
            "exposicion_bruta_max": self.exposicion_bruta_max,
            "tope_capa": self.tope_capa,
            "umbral_correlacion_pareja": self.umbral_correlacion_pareja,
            "tope_suma_pareja": self.tope_suma_pareja,
        }
        if self.tope_correlacion_portafolio is not None:
            fracciones["tope_correlacion_portafolio"] = self.tope_correlacion_portafolio
        for nombre, mapa in (("topes_tema", self.topes_tema), ("topes_tema_burbuja", self.topes_tema_burbuja),
                             ("topes_capa_especificos", self.topes_capa_especificos)):
            for k, v in mapa.items():
                fracciones[f"{nombre}[{k}]"] = v
        for nombre, v in fracciones.items():
            if not (isinstance(v, (int, float)) and math.isfinite(v) and 0 <= v <= 1):
                raise ValueError(f"Parámetro {nombre} fuera de [0, 1]: {v!r}")
        if self.max_ordenes_dia < 0 or self.max_sesiones_antiguedad < 0 or self.decimales_fraccion < 0:
            raise ValueError("max_ordenes_dia, max_sesiones_antiguedad y decimales_fraccion deben ser >= 0")
        if self.valor_minimo_orden < 0:
            raise ValueError("valor_minimo_orden debe ser >= 0")
        # Normaliza conjuntos (vienen como listas desde JSON/YAML)
        object.__setattr__(self, "tipos_permitidos", frozenset(self.tipos_permitidos))
        object.__setattr__(self, "lista_negra", frozenset(self.lista_negra))
        if self.lista_blanca is not None:
            object.__setattr__(self, "lista_blanca", frozenset(self.lista_blanca))
        object.__setattr__(self, "listas_negras", {k: frozenset(v) for k, v in self.listas_negras.items()})

    def topes_tema_vigentes(self, burbuja_activa: bool) -> dict[str, float]:
        """Topes por tema; con el interruptor H-IA5 activo se toma el menor de cada par."""
        topes = dict(self.topes_tema)
        if burbuja_activa:
            for tema, tope in self.topes_tema_burbuja.items():
                topes[tema] = min(topes.get(tema, 1.0), tope)
        return topes

    @classmethod
    def desde_dict(cls, datos: Mapping[str, Any]) -> "ParametrosRiesgo":
        validos = {f.name for f in fields(cls)}
        desconocidos = set(datos) - validos
        if desconocidos:
            raise ValueError(f"Parámetros desconocidos: {sorted(desconocidos)}")
        limpios = dict(datos)
        for k in _CONJUNTOS & set(limpios):
            if limpios[k] is not None:
                limpios[k] = frozenset(limpios[k])
        return cls(**limpios)

    @classmethod
    def desde_archivo(cls, ruta: str | Path) -> "ParametrosRiesgo":
        """Lee JSON o YAML (YAML requiere PyYAML instalado)."""
        ruta = Path(ruta)
        texto = ruta.read_text(encoding="utf-8")
        if ruta.suffix.lower() in {".yaml", ".yml"}:
            try:
                import yaml  # type: ignore[import-untyped]
            except ImportError as exc:  # pragma: no cover - depende del entorno
                raise RuntimeError("Para leer YAML instala PyYAML en el .venv o usa JSON") from exc
            datos = yaml.safe_load(texto) or {}
        else:
            datos = json.loads(texto)
        return cls.desde_dict(datos)
