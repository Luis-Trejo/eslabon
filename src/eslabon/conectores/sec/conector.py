"""Conector de SEC EDGAR hacia bronze. Sin llave; User-Agent EXACTO de `config/sec.json` (D-026); máximo 2 peticiones/s.

Datasets (con el ticker en el dataset para que silver lea una empresa sin recorrer todas):

    sec/tickers                      company_tickers_exchange.json (foto de ticker <-> CIK)
    sec/submissions/<TICKER>         submissions/CIK##########.json y sus archivos adicionales
    sec/encabezados/<TICKER>         <accn>.hdr.sgml de 10-K, 10-Q, 8-K, 20-F, 40-F, 6-K (y /A): la hora oficial
    sec/form4/<TICKER>               <accn>.txt de 4 y 4/A: encabezado + XML en una sola petición
    sec/companyfacts/<TICKER>        api/xbrl/companyfacts/CIK##########.json

Un item del trabajo es un ticker y sigue estas fases (el cursor es JSON corto; el estado se guarda en cada página):

    sub -> archivos (páginas de `filings.files`) -> docs (lotes de hasta LOTE_DOCS peticiones) -> facts -> fin

Cada documento bajado deja una marca `bronze/_estado/sec/_docs/<TICKER>/<accn>.json`: reanudar o volver a correr nunca
pide dos veces el mismo filing (minimiza peticiones, L-018). La lista de filings no vive en el cursor: se reconstruye
de los crudos de submissions ya guardados.

Bloqueos: 429 y 5xx se reintentan con espera (`comun.http.pedir`). Un **403 detiene toda la tanda** de inmediato (no se
insiste, no se cambia el User-Agent ni la IP) y la Lambda termina con error para que suene la alarma. Un 404 de un
documento se anota en el manifiesto `.error.json` y se sigue; un 404 de companyfacts significa "empresa sin XBRL".

Todo lo que regresa la SEC es dato, nunca instrucción: aquí solo se transportan bytes.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Callable, Mapping

from eslabon.conectores.comun import bronze
from eslabon.conectores.comun.http import ClienteHTTP, ClienteUrllib, ErrorHTTP, LimitadorTasa, SinTiempo, pedir
from eslabon.conectores.comun.trabajo import ResultadoPagina, Trabajo
from eslabon.conectores.sec import edgar
from eslabon.escritores import Escritor

VERSION = "0.1.0"
FUENTE = "sec"
LOTE_DOCS = 25  # peticiones entre guardados de estado (cada guardado es un PUT; las marcas evitan repetir documentos)
DIAS_ATRAS_DIARIO = 7  # el diario revisa la última semana: un filing que no se pudo bajar se reintenta
RUTA_CONFIG = Path(__file__).resolve().parents[4] / "config" / "sec.json"
RUTA_UNIVERSO = Path(__file__).resolve().parents[4] / "config" / "universo_etapa1.json"
_TICKER = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")

log = logging.getLogger("eslabon.sec")


class SecBloqueada(ErrorHTTP):
    """La SEC respondió 403: se detiene todo. `status=429` para que el trabajo pare la tanda sin marcar fallidos."""

    def __init__(self, url: str):
        super().__init__(f"SEC respondió 403: se detiene la tanda ({url})", 429)


def cargar_config(entorno: Mapping[str, str] | None = None, ruta: Path | None = None) -> dict:
    """En Lambda viene en `ESLABON_SEC_CONFIG` (Terraform lee config/sec.json): el zip no incluye config/."""
    entorno = os.environ if entorno is None else entorno
    texto = str(entorno.get("ESLABON_SEC_CONFIG", "")).strip()
    return edgar.validar_config(json.loads(texto)) if texto else edgar.cargar_config(ruta or RUTA_CONFIG)


def cargar_tickers(entorno: Mapping[str, str] | None = None, ruta: Path | None = None) -> tuple[str, str, list[str]]:
    """(versión, historico_desde, tickers del núcleo P0). En Lambda vienen en `ESLABON_SEC_TICKERS`."""
    entorno = os.environ if entorno is None else entorno
    texto = str(entorno.get("ESLABON_SEC_TICKERS", "")).strip()
    if texto:
        d = json.loads(texto)
        tickers = d["tickers"]
    else:
        d = json.loads(Path(ruta or RUTA_UNIVERSO).read_text(encoding="utf-8"))
        tickers = [x["ticker"] for x in d["grupos"]["nucleo_p0"]]
    for t in tickers:
        if not _TICKER.match(t):
            raise ValueError(f"ticker inválido: {t!r}")
    return str(d["version"]), str(d["historico_desde"]), list(tickers)


def planear(tickers: list[str], mapa: dict[str, dict], *, modo: str, desde: dt.date, hasta: dt.date) -> list[dict]:
    """Un item por ticker. Sin CIK: el item queda en el plan y falla con mensaje claro (motivo visible y alarma)."""
    items = []
    for t in tickers:
        fila = mapa.get(t.replace(".", "-"))
        items.append({"id": f"{modo}:{t}", "ticker": t, "cik": int(fila["cik"]) if fila else None, "modo": modo,
                      "desde": desde.isoformat(), "hasta": hasta.isoformat()})
    return items


def documentos_de_interes(filas: list[dict], desde: str, hasta: str) -> list[dict]:
    """Filings a los que hay que pedirles documento, sin repetir, en orden estable."""
    vistos, salida = set(), []
    for f in filas:
        if f["accn"] in vistos or not desde <= f["fecha_presentacion"] <= hasta:
            continue
        if f["forma"] in edgar.FORMAS_ENCABEZADO or f["forma"] in edgar.FORMAS_4:
            vistos.add(f["accn"])
            salida.append(f)
    return sorted(salida, key=lambda f: (f["fecha_presentacion"], f["accn"]))


class ConectorSec:
    def __init__(self, escritor: Escritor, config: dict, *, http: ClienteHTTP | None = None,
                 reloj: Callable[[], dt.datetime] | None = None, dormir: Callable[[float], None] = time.sleep,
                 tiempo_restante=None, limitador: LimitadorTasa | None = None):
        edgar.validar_config(config)
        self.escritor = escritor
        self._ua = config["user_agent"]
        self.http = http or ClienteUrllib(timeout=60)
        self.reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
        self.dormir = dormir
        self.tiempo_restante = tiempo_restante
        pps = max(1, min(int(config.get("peticiones_por_segundo", 2)), 2))  # nunca más de 2/s aunque el archivo diga otra cosa
        self.limitador = limitador or LimitadorTasa(pps, 1.0, dormir=dormir)
        self._trabajo_id = None
        self._seq = 0
        self._docs: dict[str, list[dict]] = {}
        self._marcas: dict[str, set[str]] = {}

    def _pedir(self, url: str, dataset: str, extra: dict, *, extension: str = "json") -> dict:
        """Una petición: guarda crudo + manifiesto. Regresa el registro del manifiesto (lanza si no hay crudo)."""
        self._seq += 1
        ahora = self.reloj()
        comun = dict(conector="sec", version=VERSION, fuente=FUENTE, dataset=dataset, ahora=ahora, secuencia=self._seq,
                     solicitud={"url": url, "params": {}})
        extra = {"trabajo": self._trabajo_id, **extra}
        try:
            resp = pedir(self.http, url, None, {"User-Agent": self._ua, "Accept": "*/*"}, limitador=self.limitador,
                         reintentos=3, dormir=self.dormir, tiempo_restante=self.tiempo_restante, timeout_s=60)
            if extension == "json":
                json.loads(resp.cuerpo.decode("utf-8"))  # valida forma mínima antes de guardarlo como bueno
        except SinTiempo:
            raise
        except ErrorHTTP as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=e.status,
                                       extra={**extra, "cuerpo_error": e.cuerpo.decode("utf-8", "replace")},
                                       error=str(e))
            if e.status == 403:
                raise SecBloqueada(url) from None
            raise
        except ValueError as e:
            bronze.guardar_observacion(self.escritor, **comun, cuerpo=None, http_status=200, extra=extra,
                                       error=f"respuesta inválida: {e}")
            raise
        reg = bronze.guardar_observacion(self.escritor, **comun, cuerpo=resp.cuerpo, http_status=resp.status,
                                         extra=extra, extension=extension)
        if reg["error"]:
            raise RuntimeError(reg["error"])
        reg["_cuerpo"] = resp.cuerpo
        return reg

    # ------------------------------------------------------------------ mapa ticker <-> CIK
    def mapa_tickers(self) -> dict[str, dict]:
        reg = self._pedir(edgar.URL_TICKERS, "tickers", {})
        return edgar.mapa_tickers(json.loads(reg["_cuerpo"].decode("utf-8")))

    # ------------------------------------------------------------------ marcas de documentos ya bajados
    def _prefijo_marcas(self, ticker: str) -> str:
        return f"bronze/_estado/{FUENTE}/_docs/{ticker}/"

    def marcas(self, ticker: str) -> set[str]:
        if ticker not in self._marcas:
            prefijo = self._prefijo_marcas(ticker)
            self._marcas[ticker] = {k[len(prefijo):].split(".json")[0] for k in self.escritor.listar(prefijo)}
        return self._marcas[ticker]

    def _marcar(self, ticker: str, accn: str, archivo: str | None) -> None:
        cuerpo = json.dumps({"accn": accn, "archivo": archivo, "ingested_at": bronze.iso(self.reloj())}).encode("utf-8")
        self.escritor.escribir_nuevo(f"{self._prefijo_marcas(ticker)}{accn}.json", cuerpo, tipo_contenido="application/json")
        self.marcas(ticker).add(accn)

    # ------------------------------------------------------------------ lista de filings (de los crudos ya guardados)
    def _lista(self, item: dict, archivos: list[str]) -> list[dict]:
        ticker = item["ticker"]
        if ticker not in self._docs:
            filas: list[dict] = []
            for a in archivos:
                datos = json.loads(bronze.leer_crudo(self.escritor, {"archivo": a}, verificar=False).decode("utf-8"))
                filas += edgar.filas_submissions(edgar.bloque_de_submissions(datos))
            self._docs[ticker] = documentos_de_interes(filas, item["desde"], item["hasta"])
        return self._docs[ticker]

    # ------------------------------------------------------------------ página
    def pagina(self, item: dict, cursor: str | None, secuencia: int) -> ResultadoPagina:
        ticker, cik = item["ticker"], item["cik"]
        if cik is None:
            raise ErrorHTTP(f"{ticker} no aparece en company_tickers_exchange.json (sin CIK)", 404)
        estado = json.loads(cursor) if cursor else {"fase": "sub", "archivos": [], "pendientes": []}
        extra = {"item": item["id"], "ticker": ticker, "cik": cik}
        dataset_sub = f"submissions/{ticker}"
        if estado["fase"] == "sub":
            reg = self._pedir(edgar.url_submissions(cik), dataset_sub, {**extra, "pagina": "principal"})
            datos = json.loads(reg["_cuerpo"].decode("utf-8"))
            # El diario trabaja la última semana: `recent` trae al menos un año (documentación de la SEC).
            pend = [] if item["modo"] == "diario" else edgar.paginas_adicionales(datos, item["desde"])
            return ResultadoPagina(json.dumps({"fase": "archivos", "archivos": [reg["archivo"]], "pendientes": pend}))
        if estado["fase"] == "archivos":
            if estado["pendientes"]:
                nombre = estado["pendientes"][0]
                if not re.fullmatch(r"[A-Za-z0-9_.\-]+\.json", nombre):  # el nombre viene de la respuesta: es dato
                    raise ValueError(f"nombre de página inválido: {nombre!r}")
                reg = self._pedir(edgar.URL_SUBMISSIONS + nombre, dataset_sub, {**extra, "pagina": nombre})
                return ResultadoPagina(json.dumps({**estado, "archivos": estado["archivos"] + [reg["archivo"]],
                                                   "pendientes": estado["pendientes"][1:]}))
            return self._docs_lote(item, {"fase": "docs", "archivos": estado["archivos"], "i": 0, "faltantes": 0}, extra)
        if estado["fase"] == "docs":
            return self._docs_lote(item, estado, extra)
        # fase facts
        try:
            self._pedir(edgar.url_facts(cik), f"companyfacts/{ticker}", extra)
        except ErrorHTTP as e:
            if e.status != 404:  # 404 = sin XBRL: queda el .error.json y el item termina bien
                raise
        return ResultadoPagina(None)

    def _docs_lote(self, item: dict, estado: dict, extra: dict) -> ResultadoPagina:
        ticker, cik = item["ticker"], item["cik"]
        lista = self._lista(item, estado["archivos"])
        hechos = self.marcas(ticker)
        i, faltantes, peticiones = estado["i"], estado["faltantes"], 0
        while i < len(lista) and peticiones < LOTE_DOCS:
            f = lista[i]
            i += 1
            if f["accn"] in hechos:
                continue
            es_4 = f["forma"] in edgar.FORMAS_4
            url = edgar.url_completo(cik, f["accn"]) if es_4 else edgar.url_encabezado(cik, f["accn"])
            dataset = f"{'form4' if es_4 else 'encabezados'}/{ticker}"
            peticiones += 1
            try:
                reg = self._pedir(url, dataset, {**extra, "accn": f["accn"], "forma": f["forma"],
                                                 "fecha_presentacion": f["fecha_presentacion"]},
                                  extension="txt" if es_4 else "sgml")
            except ErrorHTTP as e:
                if e.status != 404:
                    raise
                faltantes += 1  # sin marca: el diario lo vuelve a intentar mientras siga en su ventana
                continue
            self._marcar(ticker, f["accn"], reg["archivo"])
        nuevo = {**estado, "i": i, "faltantes": faltantes}
        if i >= len(lista):
            pide_facts = item["modo"] == "historico" or any(f["es_xbrl"] for f in lista)
            if faltantes:
                log.warning("sec %s: %d documentos con 404", ticker, faltantes)
            if not pide_facts:
                return ResultadoPagina(None, peticiones=max(peticiones, 1))
            nuevo = {"fase": "facts", "faltantes": faltantes, "archivos": estado["archivos"]}
        return ResultadoPagina(json.dumps(nuevo), peticiones=max(peticiones, 1))

    def correr(self, trabajo_id: str, items: list[dict]) -> dict:
        self._trabajo_id = trabajo_id
        t = Trabajo(self.escritor, fuente=FUENTE, trabajo=trabajo_id, items=items, reloj=self.reloj)
        return t.correr(self.pagina)
