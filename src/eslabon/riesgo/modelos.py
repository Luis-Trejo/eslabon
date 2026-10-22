"""Entradas y salidas del gestor de riesgo (estructuras de datos sin lógica de negocio)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import Iterable

APROBADA = "aprobada"
RECORTADA = "recortada"
RECHAZADA = "rechazada"


def _normaliza_temas(temas: str | Iterable[str] | None) -> frozenset[str]:
    if temas is None:
        return frozenset()
    if isinstance(temas, str):
        return frozenset({temas})
    return frozenset(temas)


@dataclass(frozen=True)
class Instrumento:
    """Ficha del catálogo (F3). `tipo`: etf, accion, etf_apalancado, etf_inverso, opcion, otc..."""

    simbolo: str
    tipo: str = "accion"
    capa: str | None = None
    temas: frozenset[str] = frozenset()
    lote: float = 1.0
    admite_fraccion: bool = False
    apertura: time = time(9, 30)
    cierre: time = time(16, 0)

    def __post_init__(self) -> None:
        object.__setattr__(self, "temas", _normaliza_temas(self.temas))
        if not (self.lote > 0 and math.isfinite(self.lote)):
            raise ValueError(f"{self.simbolo}: el lote debe ser positivo (recibido {self.lote})")
        if self.apertura >= self.cierre:
            raise ValueError(f"{self.simbolo}: la apertura debe ser antes del cierre")


@dataclass
class EstadoCuenta:
    """Foto de la cuenta. `posiciones` en unidades (acciones), `precios` en la moneda de la cuenta."""

    efectivo: float
    posiciones: dict[str, float] = field(default_factory=dict)
    precios: dict[str, float] = field(default_factory=dict)
    pnl_dia: float = 0.0
    capital_inicio_dia: float | None = None
    maximo_historico: float | None = None
    capital_inicial_experimento: float | None = None
    ordenes_hoy: int = 0

    def valor_posiciones(self) -> float:
        return sum(q * self.precios.get(s, float("nan")) for s, q in self.posiciones.items() if q != 0)

    @property
    def capital(self) -> float:
        return self.efectivo + self.valor_posiciones()


@dataclass
class ContextoMercado:
    """Cuándo se ejecutarían las órdenes (hora ET sin zona) y qué tan frescos están los datos."""

    momento_ejecucion: datetime
    sesiones: tuple[date, ...]
    ultima_fecha_dato: dict[str, date] = field(default_factory=dict)
    calidad_datos_ok: bool = True
    cierres_anticipados: dict[date, time] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.sesiones = tuple(sorted(set(self.sesiones)))


@dataclass
class EstadoInterruptores:
    """Interruptores vivos (en la nube viven en DynamoDB)."""

    kill_switch: bool = False
    burbuja_activa: bool = False


@dataclass
class Decision:
    """Resultado por instrumento. `motivos` son legibles en español; `congelada` = no se pudo tocar."""

    simbolo: str
    estado: str
    peso_solicitado: float
    peso_actual: float
    peso_final: float
    cantidad_actual: float
    cantidad_final: float
    congelada: bool = False
    motivos: list[str] = field(default_factory=list)

    @property
    def orden(self) -> float:
        """Unidades a comprar (+) o vender (-)."""
        return self.cantidad_final - self.cantidad_actual


@dataclass
class ResultadoRiesgo:
    operable: bool
    capital: float
    decisiones: dict[str, Decision]
    motivos_globales: list[str] = field(default_factory=list)
    alertas: list[str] = field(default_factory=list)

    def ordenes(self) -> dict[str, float]:
        """Órdenes netas (unidades) distintas de cero, en orden alfabético."""
        return {s: d.orden for s, d in sorted(self.decisiones.items()) if d.orden != 0}

    def resumen(self) -> str:
        lineas = [f"Operable: {'sí' if self.operable else 'NO'} | capital {self.capital:,.2f}"]
        lineas += [f"  [global] {m}" for m in self.motivos_globales]
        lineas += [f"  [alerta] {a}" for a in self.alertas]
        for s, d in sorted(self.decisiones.items()):
            lineas.append(
                f"  {s}: {d.estado} | solicitado {d.peso_solicitado:.2%} -> final {d.peso_final:.2%}"
                f" | orden {d.orden:+g}"
            )
            lineas += [f"      - {m}" for m in d.motivos]
        return "\n".join(lineas)
