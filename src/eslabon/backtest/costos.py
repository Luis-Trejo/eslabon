"""Modelo de costos parametrizable por broker y mercado (todo en USD, costos siempre >= 0).

Fuentes de los valores por defecto:
- IBKR Tiered: 0.0035 USD/acción, mín. 0.35 USD por orden, máx. 1 % del valor; Fixed: 0.005 USD/acción, mín. 1 USD,
  máx. 1 % (`docs/investigacion/01` §IBKR, EVIDENCIA). Las tarifas de bolsa/clearing de Tiered no están modeladas
  (parámetro `por_accion_extra`, 0 por defecto): pendiente de cuantificar.
- Alpaca: comisión 0; admite fracciones (`docs/investigacion/01`).
- SEC: 20.60 USD por millón vendido; FINRA TAF 0 en 2026 (`docs/FUENTES-Y-HORIZONTES.md` §4).
- Corea: impuesto a la venta 0.20 % (KOSPI y KOSDAQ 2026); IBKR KRX 0.06 % mín. KRW 4,000. Hong Kong: stamp duty
  0.1 % por lado; IBKR HK 0.08 % mín. HKD 18 (`docs/investigacion/02`). Los mínimos en USD usan tipos de cambio
  supuestos (1,400 KRW/USD, 7.8 HKD/USD) [NO VERIFICADO].
- Retención de dividendos: EE.UU. 10 % con W-8BEN (EVIDENCIA, `docs/investigacion/05` §3.3); HK 0 %; Corea 22 % por
  default (la tasa de tratado no está verificada).
- Spreads: mediana de 30 días del emisor al 20-oct-2026 (`FUENTES-Y-HORIZONTES.md` §4). La revisión independiente
  advierte que el spread efectivo (Abdi-Ranaldo) puede ser 2-4x: usa `multiplicador_spread` para sensibilidad.
- Deslizamiento y costo FX de fondeo: **supuestos** (no hay fuente); parametrizables.

Redondeo de la tarifa SEC al centavo hacia arriba por operación: práctica habitual de los brokers [NO VERIFICADO por
broker]; activado por defecto porque es el lado conservador.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Mapping

SEC_POR_DOLAR_2026 = 20.60 / 1_000_000


@dataclass(frozen=True)
class EsquemaComision:
    por_accion: float = 0.0
    pct: float = 0.0  # fracción del valor operado
    minimo: float = 0.0  # USD por orden
    maximo_pct: float | None = None  # tope como fracción del valor (IBKR: 1 %)
    por_accion_extra: float = 0.0  # tarifas de bolsa/clearing trasladadas (sin tope)

    def calcular(self, cantidad: float, precio: float) -> float:
        q = abs(cantidad)
        if q == 0:
            return 0.0
        valor = q * precio
        c = max(q * self.por_accion + self.pct * valor, self.minimo)
        if self.maximo_pct is not None:
            c = min(c, self.maximo_pct * valor)
        return c + q * self.por_accion_extra


@dataclass(frozen=True)
class PerfilMercado:
    nombre: str
    impuesto_compra: float = 0.0  # fracción del valor
    impuesto_venta: float = 0.0
    tarifa_sec_venta: float = 0.0  # fracción del valor vendido
    taf_por_accion_venta: float = 0.0
    taf_maximo_orden: float = 0.0
    retencion_dividendos: float = 0.0


@dataclass(frozen=True)
class PerfilBroker:
    nombre: str
    comisiones: Mapping[str, EsquemaComision]
    admite_fracciones: bool = False


MERCADO_US = PerfilMercado("US", tarifa_sec_venta=SEC_POR_DOLAR_2026, taf_por_accion_venta=0.0,
                           retencion_dividendos=0.10)
MERCADO_KR = PerfilMercado("KR", impuesto_venta=0.0020, retencion_dividendos=0.22)
MERCADO_HK = PerfilMercado("HK", impuesto_compra=0.0010, impuesto_venta=0.0010, retencion_dividendos=0.0)
MERCADOS = {"US": MERCADO_US, "KR": MERCADO_KR, "HK": MERCADO_HK}

_IBKR_KR = EsquemaComision(pct=0.0006, minimo=4_000 / 1_400)
_IBKR_HK = EsquemaComision(pct=0.0008, minimo=18 / 7.8)
IBKR_TIERED = PerfilBroker("IBKR Tiered", {
    "US": EsquemaComision(por_accion=0.0035, minimo=0.35, maximo_pct=0.01), "KR": _IBKR_KR, "HK": _IBKR_HK,
}, admite_fracciones=False)  # por TWS API no hay fracciones (ARQUITECTURA.md §8)
IBKR_FIXED = PerfilBroker("IBKR Fixed", {
    "US": EsquemaComision(por_accion=0.005, minimo=1.0, maximo_pct=0.01), "KR": _IBKR_KR, "HK": _IBKR_HK,
}, admite_fracciones=False)
ALPACA = PerfilBroker("Alpaca", {"US": EsquemaComision()}, admite_fracciones=True)
BROKERS = {"ibkr_tiered": IBKR_TIERED, "ibkr_fixed": IBKR_FIXED, "alpaca": ALPACA}

# Mediana de 30 días del emisor (pb) — FUENTES-Y-HORIZONTES.md §4. Los marcados [NV] allí se toman igual.
SPREADS_BPS = {
    "SPY": 0.13, "QQQ": 0.2, "DIA": 0.2, "GLD": 0.26, "IWM": 0.4, "XLK": 0.4, "AAPL": 0.5, "NVDA": 0.5,
    "TLT": 1.5, "XLF": 1.5, "XLE": 1.5, "EEM": 1.5, "EWY": 1.8, "FXI": 3.0, "MCHI": 3.0, "KWEB": 4.0,
}


@dataclass(frozen=True)
class DesgloseCosto:
    comision: float = 0.0
    spread: float = 0.0
    deslizamiento: float = 0.0
    sec: float = 0.0
    taf: float = 0.0
    impuesto: float = 0.0

    @property
    def total(self) -> float:
        return self.comision + self.spread + self.deslizamiento + self.sec + self.taf + self.impuesto

    def como_dict(self) -> dict[str, float]:
        return {"comision": self.comision, "spread": self.spread, "deslizamiento": self.deslizamiento,
                "sec": self.sec, "taf": self.taf, "impuesto": self.impuesto, "total": self.total}


@dataclass(frozen=True)
class ModeloCostos:
    broker: PerfilBroker = IBKR_TIERED
    mercados: Mapping[str, PerfilMercado] = field(default_factory=lambda: dict(MERCADOS))
    mercado_por_simbolo: Mapping[str, str] = field(default_factory=dict)  # faltantes -> "US"
    spreads_bps: Mapping[str, float] = field(default_factory=lambda: dict(SPREADS_BPS))
    spread_default_bps: float = 5.0  # instrumento sin dato: supuesto conservador
    multiplicador_spread: float = 1.0
    deslizamiento_bps: float = 1.0  # supuesto
    coef_deslizamiento_vol: float = 0.02  # + 2 % de la volatilidad diaria (en pb) del instrumento
    redondear_sec_al_centavo: bool = True
    costo_fx_fondeo: float = 0.005  # supuesto: 0.5 % al convertir MXN -> USD (y al regresar)

    @classmethod
    def para(cls, broker: str | PerfilBroker, **kw) -> "ModeloCostos":
        perfil = BROKERS[broker] if isinstance(broker, str) else broker
        return cls(broker=perfil, **kw)

    def sin_costos(self) -> "ModeloCostos":
        """Mismo broker (fracciones, mercados) pero todos los costos en 0. Solo para pruebas."""
        ceros = {k: replace(m, impuesto_compra=0, impuesto_venta=0, tarifa_sec_venta=0, taf_por_accion_venta=0,
                            retencion_dividendos=0) for k, m in self.mercados.items()}
        broker = replace(self.broker, comisiones={k: EsquemaComision() for k in self.broker.comisiones})
        return replace(self, broker=broker, mercados=ceros, spreads_bps={}, spread_default_bps=0.0,
                       deslizamiento_bps=0.0, coef_deslizamiento_vol=0.0, costo_fx_fondeo=0.0)

    def mercado(self, simbolo: str) -> PerfilMercado:
        nombre = self.mercado_por_simbolo.get(simbolo, "US")
        if nombre not in self.mercados:
            raise KeyError(f"{simbolo}: mercado {nombre} sin perfil")
        return self.mercados[nombre]

    def spread_bps(self, simbolo: str) -> float:
        return self.spreads_bps.get(simbolo, self.spread_default_bps) * self.multiplicador_spread

    def costo_orden(self, simbolo: str, cantidad: float, precio: float, vol_diaria: float | None = None) -> DesgloseCosto:
        """Costo de una orden (`cantidad` > 0 compra, < 0 venta) ejecutada a `precio`."""
        if cantidad == 0:
            return DesgloseCosto()
        if not (precio > 0 and math.isfinite(precio)):
            raise ValueError(f"{simbolo}: precio inválido {precio}")
        mercado = self.mercado(simbolo)
        esquema = self.broker.comisiones.get(mercado.nombre)
        if esquema is None:
            raise KeyError(f"{self.broker.nombre} no opera el mercado {mercado.nombre} ({simbolo})")
        q = abs(cantidad)
        valor = q * precio
        venta = cantidad < 0
        sec = mercado.tarifa_sec_venta * valor if venta else 0.0
        if sec and self.redondear_sec_al_centavo:
            sec = math.ceil(round(sec * 100, 9)) / 100
        taf = min(mercado.taf_por_accion_venta * q, mercado.taf_maximo_orden or math.inf) if venta else 0.0
        vol_bps = (vol_diaria or 0.0) * 1e4 if vol_diaria is not None and math.isfinite(vol_diaria) else 0.0
        return DesgloseCosto(
            comision=esquema.calcular(q, precio),
            spread=valor * self.spread_bps(simbolo) / 2 / 1e4,  # medio spread por lado
            deslizamiento=valor * (self.deslizamiento_bps + self.coef_deslizamiento_vol * vol_bps) / 1e4,
            sec=sec,
            taf=taf,
            impuesto=valor * (mercado.impuesto_venta if venta else mercado.impuesto_compra),
        )

    def costo_fx(self, monto: float) -> float:
        return abs(monto) * self.costo_fx_fondeo
