"""Conector de Tiingo EOD hacia bronze.

Endpoint (docs/CATALOGO-ENDPOINTS.md, fila TII-EOD):

    GET https://api.tiingo.com/tiingo/daily/<ticker>/prices?startDate=AAAA-MM-DD&endDate=AAAA-MM-DD&format=json
    Authorization: Token <token>
    -> [{"date": "2024-01-03T00:00:00.000Z", "open", "high", "low", "close", "volume",
         "adjOpen", "adjHigh", "adjLow", "adjClose", "adjVolume", "divCash", "splitFactor"}, ...]

Se guarda la respuesta completa tal cual (`bronze/tiingo/precios_diarios/...`); silver usa solo las columnas crudas
(`open..volume`) y saca las acciones corporativas de `divCash` y `splitFactor`. Las columnas `adj*` quedan en bronze
como referencia, pero el ajuste lo hacemos nosotros.

Límites del plan gratuito (catálogo V22): **50 peticiones/hora, 1,000/día, 500 símbolos únicos/mes**. Como la
ventana es por hora (no por proceso), la cuota se lleva en bronze (`bronze/_estado/tiingo/_cuota/`) con las marcas
de tiempo de las últimas 24 h y los símbolos usados en el mes. Topes con margen: 45/h, 900/día, 450 símbolos/mes.
Cada invocación hace como máximo lo que deje la cuota y se detiene limpia; la siguiente sigue donde quedó.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import time
from typing import Callable

from eslabon.conectores.comun import bronze, fechas
from eslabon.conectores.comun.http import ClienteHTTP, ClienteUrllib, ErrorHTTP, SinTiempo, pedir
from eslabon.conectores.comun.trabajo import ResultadoPagina, Trabajo, cargar_estado, prefijo_estado
from eslabon.conectores.comun.universo import Universo, para_tiingo
from eslabon.escritores import Escritor

VERSION = "0.1.0"
FUENTE = "tiingo"
DATASET = "precios_diarios"
DATASETS = (DATASET,)
URL_PRECIOS = "https://api.tiingo.com/tiingo/daily/{ticker}/prices"
LIMITE_HORA = 45  # plan gratuito: 50/h
LIMITE_DIA = 900  # plan gratuito: 1,000/día
LIMITE_SIMBOLOS_MES = 450  # plan gratuito: 500 símbolos únicos/mes
DIAS_ATRAS_DIARIO = 10
TRABAJO_CUOTA = "_cuota"

log = logging.getLogger("eslabon.tiingo")


def _iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class CuotaTiingo:
    """Cuota compartida entre invocaciones, persistida en bronze (append-only)."""

    def __init__(self, escritor: Escritor, reloj: Callable[[], dt.datetime], *, limite_hora: int = LIMITE_HORA,
                 limite_dia: int = LIMITE_DIA, limite_simbolos_mes: int = LIMITE_SIMBOLOS_MES):
        self.escritor, self.reloj = escritor, reloj
        self.limite_hora, self.limite_dia, self.limite_simbolos_mes = limite_hora, limite_dia, limite_simbolos_mes
        previo = cargar_estado(escritor, FUENTE, TRABAJO_CUOTA) or {}
        self.marcas = [dt.datetime.fromisoformat(m.replace("Z", "+00:00")) for m in previo.get("peticiones", [])]
        self.simbolos_mes: dict[str, list[str]] = previo.get("simbolos_mes", {})
        self._cambio = False
        self._seq = 0

    def _podar(self, ahora: dt.datetime) -> None:
        self.marcas = [m for m in self.marcas if ahora - m < dt.timedelta(hours=24)]
        mes = f"{ahora:%Y-%m}"
        self.simbolos_mes = {k: v for k, v in self.simbolos_mes.items() if k >= mes}

    def disponible(self, ticker: str | None = None) -> bool:
        ahora = self.reloj()
        self._podar(ahora)
        ultima_hora = sum(1 for m in self.marcas if ahora - m < dt.timedelta(hours=1))
        if ultima_hora >= self.limite_hora or len(self.marcas) >= self.limite_dia:
            return False
        if ticker is not None:
            usados = self.simbolos_mes.get(f"{ahora:%Y-%m}", [])
            if ticker not in usados and len(usados) >= self.limite_simbolos_mes:
                return False
        return True

    def registrar(self, ticker: str) -> None:
        ahora = self.reloj()
        self.marcas.append(ahora)
        usados = self.simbolos_mes.setdefault(f"{ahora:%Y-%m}", [])
        if ticker not in usados:
            usados.append(ticker)
        self._cambio = True

    def resumen(self) -> dict:
        ahora = self.reloj()
        self._podar(ahora)
        return {
            "ultima_hora": sum(1 for m in self.marcas if ahora - m < dt.timedelta(hours=1)),
            "ultimas_24h": len(self.marcas),
            "simbolos_mes": len(self.simbolos_mes.get(f"{ahora:%Y-%m}", [])),
        }

    def guardar(self) -> str | None:
        if not self._cambio:
            return None
        ahora = self.reloj()
        self._podar(ahora)
        self._seq += 1
        cuerpo = {"peticiones": [_iso(m) for m in sorted(self.marcas)], "simbolos_mes": self.simbolos_mes,
                  "actualizado": _iso(ahora)}
        llave = f"{prefijo_estado(FUENTE, TRABAJO_CUOTA)}{ahora:%Y%m%dT%H%M%S}Z_{self._seq:04d}.json"
        self._cambio = False
        return self.escritor.escribir_nuevo(llave, json.dumps(cuerpo, sort_keys=True).encode("utf-8"),
                                            tipo_contenido="application/json")


def planear(universo: Universo, *, modo: str, desde: dt.date, hasta: dt.date, simbolos: list[str] | None = None,
            datasets: tuple[str, ...] = DATASETS) -> list[dict]:
    """Un item (= una petición) por ticker: Tiingo regresa todo el rango en una sola respuesta."""
    if set(datasets) - set(DATASETS):
        raise ValueError(f"datasets desconocidos: {sorted(set(datasets) - set(DATASETS))}")
    ini = desde - dt.timedelta(days=DIAS_ATRAS_DIARIO) if modo == "diario" else desde
    return [
        {"id": f"{DATASET}:{para_tiingo(t)}:{ini}:{hasta}", "dataset": DATASET, "ticker": para_tiingo(t),
         "inicio": ini.isoformat(), "fin": hasta.isoformat()}
        for t in (simbolos or universo.diario)
    ]


def contar(datos) -> tuple[int, list[str]]:
    """Valida la respuesta (lista JSON). Regresa (filas, fechas mínima y máxima)."""
    if isinstance(datos, dict) and "detail" in datos:
        texto = str(datos["detail"]).lower()
        if "allocation" in texto or "limit" in texto:  # NO VERIFICADO: forma del aviso de límite de Tiingo
            raise ErrorHTTP("Tiingo avisó límite de peticiones", 429)
        raise ValueError(f"Tiingo respondió un aviso en vez de datos: {str(datos['detail'])[:200]}")
    if not isinstance(datos, list):
        raise ValueError(f"se esperaba una lista JSON y llegó {type(datos).__name__}")
    fechas_ = sorted(str(r.get("date", ""))[:10] for r in datos if isinstance(r, dict))
    return len(datos), ([fechas_[0], fechas_[-1]] if fechas_ else [])


class ConectorTiingo:
    def __init__(self, escritor: Escritor, credenciales: dict, *, http: ClienteHTTP | None = None,
                 reloj: Callable[[], dt.datetime] | None = None, dormir: Callable[[float], None] = time.sleep,
                 tiempo_restante=None, cuota: CuotaTiingo | None = None):
        self.escritor = escritor
        self._encabezados = {"Authorization": f"Token {credenciales['token']}", "Content-Type": "application/json"}
        self.http = http or ClienteUrllib()
        self.reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
        self.dormir = dormir
        self.tiempo_restante = tiempo_restante
        self.cuota = cuota or CuotaTiingo(escritor, self.reloj)
        self._trabajo_id = None

    def __repr__(self) -> str:
        return "ConectorTiingo(token=***)"

    def pagina(self, item: dict, cursor: str | None, secuencia: int) -> ResultadoPagina:
        try:
            return self._pagina(item, secuencia)
        finally:
            self.cuota.guardar()  # la cuota se persiste después de cada petición (si la Lambda muere, no se pierde)

    def _pagina(self, item: dict, secuencia: int) -> ResultadoPagina:
        ahora = self.reloj()
        url = URL_PRECIOS.format(ticker=item["ticker"].lower())
        params = {"startDate": item["inicio"], "endDate": item["fin"], "format": "json"}
        solicitud = {"url": url, "params": params}
        comun = dict(conector="tiingo", version=VERSION, fuente=FUENTE, dataset=DATASET, ahora=ahora,
                     secuencia=secuencia, solicitud=solicitud)
        extra = {"trabajo": self._trabajo_id, "item": item["id"], "ticker": item["ticker"]}
        # Sin reintentos automáticos: cada intento gasta cuota por hora; el trabajo reintenta en otra tanda.
        self.cuota.registrar(item["ticker"])
        try:
            resp = pedir(self.http, url, params, self._encabezados, reintentos=0, dormir=self.dormir,
                         tiempo_restante=self.tiempo_restante)
            datos = json.loads(resp.cuerpo.decode("utf-8"))
            filas, rango = contar(datos)
        except SinTiempo:
            raise
        except ErrorHTTP as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=e.status,
                                       extra={**extra, "cuerpo_error": e.cuerpo.decode("utf-8", "replace")},
                                       error=str(e))
            raise
        except ValueError as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=200, extra=extra,
                                       error=f"respuesta inválida: {e}")
            raise
        reg = bronze.guardar_observacion(self.escritor, **comun, cuerpo=resp.cuerpo, http_status=resp.status,
                                         extra={**extra, "filas": filas, "rango_fechas": rango,
                                                "simbolos": [item["ticker"]]})
        if reg["error"]:
            raise RuntimeError(reg["error"])
        return ResultadoPagina(None)

    def correr(self, trabajo_id: str, items: list[dict]) -> dict:
        self._trabajo_id = trabajo_id
        t = Trabajo(self.escritor, fuente=FUENTE, trabajo=trabajo_id, items=items, reloj=self.reloj)
        try:
            resumen = t.correr(self.pagina, puede_pedir=lambda item: self.cuota.disponible(item["ticker"]))
        finally:
            self.cuota.guardar()
        resumen["cuota"] = self.cuota.resumen()
        return resumen
