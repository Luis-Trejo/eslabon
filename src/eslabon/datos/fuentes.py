"""Interfaz de fuentes de barras diarias crudas + acciones corporativas (el ajuste lo hacemos nosotros).

Formato común (DataFrame "largo"):
- `barras_crudas`: columnas `fecha` (datetime64, sesión), `simbolo`, `apertura`, `maximo`, `minimo`, `cierre`,
  `volumen`. Precios **sin ajustar** (los que se vieron ese día).
- `acciones_corporativas`: columnas `fecha` (fecha ex), `simbolo`, `split` (acciones nuevas por cada vieja; 1 = sin
  split) y `dividendo` (monto en efectivo por acción, ya en términos post-split de esa fecha; 0 = sin dividendo).

`FuenteTiingo` y `FuenteAlpaca` funcionan en dos modos:
- **bronze** (`bronze=<Escritor>`): leen lo que ya bajaron los conectores (`eslabon.conectores.*`), verificando el
  sha256 de cada crudo. No necesitan credenciales. Por llave gana la observación más reciente.
- **API**: piden directo a la API (sin guardar nada) con el mismo parseo que silver. Requieren credenciales:
  `ESLABON_ALPACA_KEY_ID`/`ESLABON_ALPACA_SECRET` (alias `APCA_API_KEY_ID`/`APCA_API_SECRET_KEY`) y
  `ESLABON_TIINGO_TOKEN` (alias `TIINGO_API_KEY`), o SSM si existe `ESLABON_SSM_PREFIJO`. Nunca se imprimen.

Para ingesta reproducible usa los conectores (guardan crudo y manifiesto); el modo API es para exploración.
"""

from __future__ import annotations

import datetime as dt
import json
from abc import ABC, abstractmethod
from typing import Iterable, Mapping

import pandas as pd

from eslabon.conectores.comun import bronze as br
from eslabon.conectores.comun import credenciales as cr
from eslabon.conectores.comun.credenciales import SinCredenciales
from eslabon.conectores.comun.fechas import iso_utc
from eslabon.conectores.comun.http import ClienteHTTP, ClienteUrllib, LimitadorTasa, pedir
from eslabon.conectores.comun.universo import para_alpaca, para_tiingo, trozos
from eslabon.silver import parseo

COLUMNAS_BARRAS = ["fecha", "simbolo", "apertura", "maximo", "minimo", "cierre", "volumen"]
COLUMNAS_ACCIONES = ["fecha", "simbolo", "split", "dividendo"]

__all__ = ["COLUMNAS_ACCIONES", "COLUMNAS_BARRAS", "FuenteAlpaca", "FuenteBarras", "FuenteTiingo", "SinCredenciales"]


class FuenteBarras(ABC):
    """Fuente de barras diarias crudas y acciones corporativas."""

    nombre: str = "abstracta"

    @abstractmethod
    def barras_crudas(self, simbolos: Iterable[str], inicio: str | pd.Timestamp, fin: str | pd.Timestamp) -> pd.DataFrame:
        """Barras diarias SIN ajustar en el formato de `COLUMNAS_BARRAS`."""

    @abstractmethod
    def acciones_corporativas(
        self, simbolos: Iterable[str], inicio: str | pd.Timestamp, fin: str | pd.Timestamp
    ) -> pd.DataFrame:
        """Splits y dividendos por fecha ex en el formato de `COLUMNAS_ACCIONES`."""


# ------------------------------------------------------------------ armado común


def _fecha(x) -> dt.date:
    return pd.Timestamp(x).date()


def _ultimo_por_llave(filas: list[tuple[str, dict]], llave: tuple[str, ...]) -> list[dict]:
    """filas = [(ingested_at, fila)]; gana la más reciente por llave."""
    mejor: dict[tuple, tuple[str, dict]] = {}
    for ing, f in filas:
        k = tuple(f[c] for c in llave)
        if k not in mejor or ing > mejor[k][0]:
            mejor[k] = (ing, f)
    return [v[1] for v in mejor.values()]


def _df_barras(filas: list[dict], simbolos: set[str], ini: dt.date, fin: dt.date) -> pd.DataFrame:
    sel = [f for f in filas if f["ticker"] in simbolos and f["fecha"] and ini <= f["fecha"] <= fin]
    if not sel:
        return pd.DataFrame(columns=COLUMNAS_BARRAS)
    df = pd.DataFrame(sel).rename(columns={"ticker": "simbolo"})
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["volumen"] = df["volumen"].astype(float)
    return df[COLUMNAS_BARRAS].sort_values(["fecha", "simbolo"]).reset_index(drop=True)


def _df_acciones(filas: list[dict], simbolos: set[str], ini: dt.date, fin: dt.date) -> pd.DataFrame:
    sel = [f for f in filas if f["ticker"] in simbolos and ini <= f["fecha_ex"] <= fin
           and f["tipo"] in ("split", "split_inverso", "dividendo")]
    if not sel:
        return pd.DataFrame(columns=COLUMNAS_ACCIONES)
    df = pd.DataFrame(sel).rename(columns={"ticker": "simbolo", "fecha_ex": "fecha", "factor_split": "split"})
    df["fecha"] = pd.to_datetime(df["fecha"])
    # Un split y un dividendo el mismo día van en una sola fila (como espera el ajuste).
    df = df.groupby(["fecha", "simbolo"], as_index=False).agg(split=("split", "prod"), dividendo=("dividendo", "sum"))
    return df[COLUMNAS_ACCIONES].sort_values(["fecha", "simbolo"]).reset_index(drop=True)


def _canonicos(simbolos: Iterable[str]) -> set[str]:
    return {parseo.ticker_canonico(s) for s in simbolos}


class _FuenteConBronze(FuenteBarras):
    fuente: str = ""
    dataset_barras: str = ""
    dataset_acciones: str = ""

    def _de_bronze(self, dataset: str, de_barras: bool) -> list[tuple[str, dict]]:
        filas = []
        for llave in br.listar_manifiestos_ok(self._bronze, self.fuente, dataset):
            man = br.leer_manifiesto(self._bronze, llave)
            if not man.get("archivo"):
                continue
            crudo = br.leer_crudo(self._bronze, man, verificar=True)
            parse = parseo.filas_barras if de_barras else parseo.filas_acciones
            filas += [(man["ingested_at"], f) for f in parse(self.fuente, dataset, man, crudo)]
        return filas


# ------------------------------------------------------------------ Tiingo


class FuenteTiingo(_FuenteConBronze):
    """Tiingo EOD (`/tiingo/daily/<ticker>/prices`): precios crudos más `divCash` y `splitFactor`."""

    nombre = "tiingo"
    fuente = "tiingo"
    dataset_barras = dataset_acciones = "precios_diarios"
    VARIABLE = "ESLABON_TIINGO_TOKEN"

    def __init__(self, entorno: Mapping[str, str] | None = None, *, bronze=None, http: ClienteHTTP | None = None,
                 cliente_ssm=None):
        self._bronze = bronze
        self._http = http
        self._llave = None
        if bronze is None:
            self._llave = cr.obtener(cr.TIINGO, self.nombre, entorno=entorno, cliente_ssm=cliente_ssm)["token"]
        self._cache: dict = {}

    def __repr__(self) -> str:  # nunca mostrar la llave
        return f"FuenteTiingo(modo={'bronze' if self._bronze is not None else 'api'}, llave=***)"

    def _de_api(self, simbolos: Iterable[str], ini: dt.date, fin: dt.date) -> list[tuple[str, dict, bytes]]:
        from eslabon.conectores.tiingo.conector import URL_PRECIOS, contar

        http = self._http or ClienteUrllib()
        salida = []
        for s in sorted(set(simbolos)):
            t = para_tiingo(s)
            params = {"startDate": ini.isoformat(), "endDate": fin.isoformat(), "format": "json"}
            resp = pedir(http, URL_PRECIOS.format(ticker=t.lower()), params, {"Authorization": f"Token {self._llave}"},
                         reintentos=0)
            contar(json.loads(resp.cuerpo.decode("utf-8")))
            salida.append((iso_utc(dt.datetime.now(dt.timezone.utc)), {"ticker": t}, resp.cuerpo))
        return salida

    def _filas(self, simbolos, ini, fin, de_barras: bool) -> list[dict]:
        if self._bronze is not None:
            filas = self._de_bronze(self.dataset_barras, de_barras)
        else:
            clave = (tuple(sorted(set(simbolos))), ini, fin)
            if clave not in self._cache:  # barras y acciones salen de la misma respuesta: una sola petición
                self._cache[clave] = self._de_api(simbolos, ini, fin)
            parse = parseo.filas_barras if de_barras else parseo.filas_acciones
            filas = [(ing, f) for ing, man, crudo in self._cache[clave] for f in parse("tiingo", "precios_diarios", man, crudo)]
        return _ultimo_por_llave(filas, ("ticker", "fecha") if de_barras else ("ticker", "fecha_ex", "tipo"))

    def barras_crudas(self, simbolos, inicio, fin) -> pd.DataFrame:
        ini, fin_ = _fecha(inicio), _fecha(fin)
        return _df_barras(self._filas(simbolos, ini, fin_, True), _canonicos(simbolos), ini, fin_)

    def acciones_corporativas(self, simbolos, inicio, fin) -> pd.DataFrame:
        ini, fin_ = _fecha(inicio), _fecha(fin)
        return _df_acciones(self._filas(simbolos, ini, fin_, False), _canonicos(simbolos), ini, fin_)


# ------------------------------------------------------------------ Alpaca


class FuenteAlpaca(_FuenteConBronze):
    """Alpaca Market Data (`/v2/stocks/bars` con `adjustment=raw` y `/v1/corporate-actions`)."""

    nombre = "alpaca"
    fuente = "alpaca"
    dataset_barras = "barras_1d"
    dataset_acciones = "acciones_corporativas"
    VARIABLES = ("ESLABON_ALPACA_KEY_ID", "ESLABON_ALPACA_SECRET")

    def __init__(self, entorno: Mapping[str, str] | None = None, *, bronze=None, http: ClienteHTTP | None = None,
                 feed: str = "sip", cliente_ssm=None):
        self._bronze = bronze
        self._http = http
        self._feed = feed
        self._cred = None
        if bronze is None:
            self._cred = cr.obtener(cr.ALPACA, self.nombre, entorno=entorno, cliente_ssm=cliente_ssm)

    def __repr__(self) -> str:
        return f"FuenteAlpaca(modo={'bronze' if self._bronze is not None else 'api'}, llaves=***)"

    def _de_api(self, dataset: str, simbolos, ini: dt.date, fin: dt.date) -> list[tuple[str, dict]]:
        from eslabon.conectores.alpaca import conector as ca

        http = self._http or ClienteUrllib()
        limitador = LimitadorTasa(ca.PETICIONES_POR_MINUTO, 60.0)
        encabezados = {"APCA-API-KEY-ID": self._cred["key_id"], "APCA-API-SECRET-KEY": self._cred["secret"]}
        ahora = dt.datetime.now(dt.timezone.utc)
        filas = []
        for grupo in trozos(sorted({para_alpaca(s) for s in simbolos}), ca.SIMBOLOS_POR_PETICION):
            item = {"dataset": dataset, "simbolos": grupo, "inicio": ini.isoformat(), "fin": fin.isoformat(),
                    "feed": self._feed}
            url, params = ca.params_de(item, ahora)
            while True:
                resp = pedir(http, url, params, encabezados, limitador=limitador)
                datos = json.loads(resp.cuerpo.decode("utf-8"))
                ca.contar(dataset, datos)
                parse = parseo.filas_barras if dataset == "barras_1d" else parseo.filas_acciones
                filas += [(iso_utc(ahora), f) for f in parse("alpaca", dataset, {}, resp.cuerpo)]
                if not datos.get("next_page_token"):
                    break
                params = {**params, "page_token": datos["next_page_token"]}
        return filas

    def barras_crudas(self, simbolos, inicio, fin) -> pd.DataFrame:
        ini, fin_ = _fecha(inicio), _fecha(fin)
        filas = (self._de_bronze("barras_1d", True) if self._bronze is not None
                 else self._de_api("barras_1d", simbolos, ini, fin_))
        return _df_barras(_ultimo_por_llave(filas, ("ticker", "fecha")), _canonicos(simbolos), ini, fin_)

    def acciones_corporativas(self, simbolos, inicio, fin) -> pd.DataFrame:
        ini, fin_ = _fecha(inicio), _fecha(fin)
        filas = (self._de_bronze("acciones_corporativas", False) if self._bronze is not None
                 else self._de_api("acciones_corporativas", simbolos, ini, fin_))
        return _df_acciones(_ultimo_por_llave(filas, ("ticker", "fecha_ex", "tipo")), _canonicos(simbolos), ini, fin_)
