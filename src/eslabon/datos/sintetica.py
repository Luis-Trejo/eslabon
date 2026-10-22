"""Fuente sintética (solo para pruebas): caminatas lognormales correlacionadas, con splits y dividendos opcionales.

Los precios que entrega son CRUDOS: el día ex de un split la serie cae a 1/r y el día ex de un dividendo cae por el
monto pagado, igual que en una fuente real. Días hábiles de lunes a viernes, sin feriados.
"""

from __future__ import annotations

from typing import Iterable, Mapping

import numpy as np
import pandas as pd

from .fuentes import COLUMNAS_ACCIONES, COLUMNAS_BARRAS, FuenteBarras


class FuenteSintetica(FuenteBarras):
    """Genera todo en el constructor (determinista con `semilla`) y filtra por símbolo y fechas al pedir.

    - `mu`, `sigma`: anuales (float o dict por símbolo). `correlacion`: con un factor común.
    - `splits`: {(simbolo, fecha): razon}. `dividendos`: {(simbolo, fecha): rendimiento} (fracción del precio previo).
    - `inicio_cotizacion`: {simbolo: fecha} para simular instrumentos que empiezan a cotizar después.
    """

    nombre = "sintetica"

    def __init__(
        self, simbolos: Iterable[str], inicio="2015-01-01", fin="2020-12-31", semilla: int = 0,
        mu: float | Mapping[str, float] = 0.06, sigma: float | Mapping[str, float] = 0.18,
        correlacion: float = 0.3, precio_inicial: float | Mapping[str, float] = 100.0,
        splits: Mapping[tuple[str, str], float] | None = None,
        dividendos: Mapping[tuple[str, str], float] | None = None,
        inicio_cotizacion: Mapping[str, str] | None = None, fraccion_nocturna: float = 0.3,
    ):
        self.simbolos = list(simbolos)
        fechas = pd.bdate_range(inicio, fin)
        n, k = len(fechas), len(self.simbolos)
        rng = np.random.default_rng(semilla)

        def por_simbolo(v, s):
            return float(v[s]) if isinstance(v, Mapping) else float(v)

        mu_a = np.array([por_simbolo(mu, s) for s in self.simbolos])
        sd_a = np.array([por_simbolo(sigma, s) for s in self.simbolos])
        p0 = np.array([por_simbolo(precio_inicial, s) for s in self.simbolos])
        sd_d = sd_a / np.sqrt(252)
        deriva = mu_a / 252 - 0.5 * sd_d**2

        def choque() -> np.ndarray:
            comun = rng.standard_normal((n, 1))
            propio = rng.standard_normal((n, k))
            return np.sqrt(correlacion) * comun + np.sqrt(1 - correlacion) * propio

        r_noche = deriva * fraccion_nocturna + sd_d * np.sqrt(fraccion_nocturna) * choque()
        r_dia = deriva * (1 - fraccion_nocturna) + sd_d * np.sqrt(1 - fraccion_nocturna) * choque()
        ruido_h = np.abs(rng.standard_normal((n, k))) * 0.3 * sd_d
        ruido_l = np.abs(rng.standard_normal((n, k))) * 0.3 * sd_d
        vol = np.exp(rng.normal(14, 0.5, (n, k)))

        pos_fecha = {f: i for i, f in enumerate(fechas)}
        pos_sim = {s: j for j, s in enumerate(self.simbolos)}
        razon = np.ones((n, k))
        rend_div = np.zeros((n, k))
        for nombre, mapa, destino in (("split", splits, razon), ("dividendo", dividendos, rend_div)):
            for (s, f), v in (mapa or {}).items():
                f = pd.Timestamp(f)
                if f not in pos_fecha or s not in pos_sim:
                    raise ValueError(f"{nombre} de {s} en {f.date()}: fecha o símbolo fuera del rango sintético")
                destino[pos_fecha[f], pos_sim[s]] = v

        ap, ci = np.empty((n, k)), np.empty((n, k))
        monto_div = np.zeros((n, k))
        previo = p0.copy()
        for i in range(n):
            base = previo / razon[i]
            monto_div[i] = np.round(rend_div[i] * base, 6)
            ap[i] = (base - monto_div[i]) * np.exp(r_noche[i])
            ci[i] = ap[i] * np.exp(r_dia[i])
            previo = ci[i]
        hi = np.maximum(ap, ci) * (1 + ruido_h)
        lo = np.minimum(ap, ci) * (1 - ruido_l)

        filas, acciones = [], []
        for j, s in enumerate(self.simbolos):
            desde = pd.Timestamp((inicio_cotizacion or {}).get(s, fechas[0]))
            m = fechas >= desde
            filas.append(pd.DataFrame({
                "fecha": fechas[m], "simbolo": s, "apertura": ap[m, j], "maximo": hi[m, j], "minimo": lo[m, j],
                "cierre": ci[m, j], "volumen": np.round(vol[m, j]),
            }))
            hay = m & ((razon[:, j] != 1) | (monto_div[:, j] != 0))
            if hay.any():
                acciones.append(pd.DataFrame({"fecha": fechas[hay], "simbolo": s, "split": razon[hay, j],
                                              "dividendo": monto_div[hay, j]}))
        self._barras = pd.concat(filas, ignore_index=True)[COLUMNAS_BARRAS]
        self._acciones = (pd.concat(acciones, ignore_index=True)[COLUMNAS_ACCIONES] if acciones
                          else pd.DataFrame(columns=COLUMNAS_ACCIONES))

    def _filtra(self, df: pd.DataFrame, simbolos, inicio, fin) -> pd.DataFrame:
        simbolos = set(simbolos)
        m = df["simbolo"].isin(simbolos) & (df["fecha"] >= pd.Timestamp(inicio)) & (df["fecha"] <= pd.Timestamp(fin))
        return df.loc[m].reset_index(drop=True)

    def barras_crudas(self, simbolos, inicio, fin) -> pd.DataFrame:
        return self._filtra(self._barras, simbolos, inicio, fin)

    def acciones_corporativas(self, simbolos, inicio, fin) -> pd.DataFrame:
        return self._filtra(self._acciones, simbolos, inicio, fin)
