"""Bronze (OpenFIGI) -> silver `identidad_valores`: identidad de cada ticker con vigencia (L-024).

    silver/identidad_valores/datos.parquet     [ticker, valid_from, figi]
    silver/_estado/identidad.json
    silver/_calidad/fecha=AAAA-MM-DD/<HHMMSS>Z_identidad.json

Cada foto semanal se compara por ticker con lo vigente: si cambió cualquier atributo (FIGI, ShareClassFIGI, nombre, tipo),
se cierra lo anterior (`valid_to` = día antes de la foto) y se abre lo nuevo (`valid_from` = fecha de la foto, ET).
`valid_to = 9999-12-31` = sigue vigente. Qué identidad tenía T el día D: `valid_from <= D <= valid_to`.

**Límite honesto:** `valid_from` es desde cuándo lo **observamos**, no desde cuándo es cierto: la primera foto no prueba
nada del pasado (OpenFIGI hoy dice "COHERENT CORP" para un ticker que antes de 2022 era II-VI). Para el pasado: el nombre
del filing en `sec_filings`. Un ticker sin mapeo queda con `figi` NULL, `estado = 'sin_mapeo'` y el motivo de la API.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
from collections import defaultdict
from typing import Callable

import pyarrow as pa

from eslabon.conectores.comun import bronze
from eslabon.conectores.comun.fechas import fecha_et
from eslabon.escritores import Escritor
from eslabon.silver.transformar import PROCEDENCIA, _fecha_ingesta, _instante, a_parquet, de_parquet

log = logging.getLogger("eslabon.silver.identidad")

FUENTE, DATASET = "openfigi", "mapeo"
LLAVE_TABLA = "silver/identidad_valores/datos.parquet"
LLAVE_ESTADO = "silver/_estado/identidad.json"
ABIERTO = dt.date(9999, 12, 31)
_UN_DIA = dt.timedelta(days=1)
ATRIBUTOS = ("figi", "composite_figi", "share_class_figi", "nombre", "exch_code", "tipo", "tipo2", "sector_mercado",
             "estado", "motivo")
IDENTIDAD_DURA = ("figi", "share_class_figi")  # un cambio aquí es otro valor; lo demás puede ser un renombre
ESQUEMA_IDENTIDAD = pa.schema([
    ("ticker", pa.string()), ("figi", pa.string()), ("composite_figi", pa.string()), ("share_class_figi", pa.string()),
    ("nombre", pa.string()), ("exch_code", pa.string()), ("tipo", pa.string()), ("tipo2", pa.string()),
    ("sector_mercado", pa.string()), ("estado", pa.string()), ("motivo", pa.string()), ("es_control", pa.bool_()),
    ("valid_from", pa.date32()), ("valid_to", pa.date32()), ("ultimo_visto", pa.date32()),
    *PROCEDENCIA,
])


def fotos_de_respuesta(manifiesto: dict, crudo: bytes) -> dict[str, list[dict]]:
    """Ticker -> filas de esta foto. La API responde en el mismo orden de los jobs."""
    datos = json.loads(crudo.decode("utf-8"))
    tickers = manifiesto["tickers"]
    if len(datos) != len(tickers):
        raise ValueError(f"{len(datos)} resultados para {len(tickers)} tickers")
    prov = {"ingested_at": _instante(manifiesto["ingested_at"]), "sha256_origen": manifiesto["sha256"],
            "archivo_origen": manifiesto["archivo"]}
    controles = set(manifiesto.get("controles") or [])
    salida: dict[str, list[dict]] = {}
    for t, r in zip(tickers, datos):
        base = {"ticker": t, "es_control": t in controles, **prov}
        if r.get("data"):
            salida[t] = [{**base, "figi": x.get("figi"), "composite_figi": x.get("compositeFIGI"),
                          "share_class_figi": x.get("shareClassFIGI"), "nombre": x.get("name"),
                          "exch_code": x.get("exchCode"), "tipo": x.get("securityType"), "tipo2": x.get("securityType2"),
                          "sector_mercado": x.get("marketSector"), "estado": "mapeado", "motivo": None} for x in r["data"]]
        else:
            salida[t] = [{**base, "figi": None, "composite_figi": None, "share_class_figi": None, "nombre": None,
                          "exch_code": None, "tipo": None, "tipo2": None, "sector_mercado": None, "estado": "sin_mapeo",
                          "motivo": str(r.get("warning") or r.get("error") or "sin datos")[:200]}]
    return salida


def _firma(f: dict) -> tuple:
    return tuple(f.get(a) for a in ATRIBUTOS)


def aplicar_foto(filas: list[dict], ticker: str, foto: list[dict], fecha: dt.date) -> list[dict]:
    """Aplica una foto a `filas` (de todos los tickers, en sitio). Regresa los cambios detectados."""
    vigentes = {_firma(f): f for f in filas if f["ticker"] == ticker and f["valid_to"] == ABIERTO}
    nuevas = {_firma(f): f for f in foto}
    if vigentes and min(f["valid_from"] for f in vigentes.values()) > fecha:
        return []  # foto anterior a lo que ya se procesó (reproceso): no cambia la historia
    cambios = []
    for firma, f in vigentes.items():
        if firma in nuevas:
            f["ultimo_visto"] = max(f["ultimo_visto"], fecha)
        else:
            f["valid_to"] = max(f["valid_from"], fecha - _UN_DIA)
    for firma, f in nuevas.items():
        if firma not in vigentes:
            filas.append({**f, "valid_from": fecha, "valid_to": ABIERTO, "ultimo_visto": fecha})
    if vigentes and set(vigentes) != set(nuevas):
        antes, despues = list(vigentes.values())[0], list(nuevas.values())[0]
        cambios.append({"ticker": ticker, "fecha": str(fecha),
                        "dura": any(antes.get(a) != despues.get(a) for a in IDENTIDAD_DURA),
                        "antes": {a: antes.get(a) for a in ("figi", "share_class_figi", "nombre", "estado")},
                        "despues": {a: despues.get(a) for a in ("figi", "share_class_figi", "nombre", "estado")}})
    return cambios


def transformar_identidad(bronze_escritor: Escritor, almacen, *, reloj: Callable[[], dt.datetime] | None = None,
                          reconstruir: bool = False, desde: str | None = None) -> dict:
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    ahora = reloj()
    previo = almacen.leer(LLAVE_ESTADO)
    estado = json.loads(previo.decode("utf-8")) if previo else {}
    desde_fecha = None if reconstruir else (desde or estado.get("procesado_hasta"))
    existente = None if reconstruir else almacen.leer(LLAVE_TABLA)
    filas = de_parquet(existente) if existente else []
    errores: list[dict] = []
    cambios: list[dict] = []
    manifiestos, max_ingesta = 0, estado.get("procesado_hasta")
    fotos = defaultdict(list)
    for llave in bronze.listar_manifiestos_ok(bronze_escritor, FUENTE, DATASET, desde_fecha):
        man = bronze.leer_manifiesto(bronze_escritor, llave)
        if not man.get("archivo") or man.get("error"):
            continue
        try:
            for t, foto in fotos_de_respuesta(man, bronze.leer_crudo(bronze_escritor, man, verificar=True)).items():
                fotos[t].append(foto)
        except Exception as e:
            errores.append({"manifiesto": llave, "error": f"{type(e).__name__}: {e}"[:300]})
            continue
        manifiestos += 1
        fi = _fecha_ingesta(llave)
        if fi and (max_ingesta is None or fi > max_ingesta):
            max_ingesta = fi
    for ticker, lista in sorted(fotos.items()):
        for foto in sorted(lista, key=lambda f: f[0]["ingested_at"]):
            cambios += aplicar_foto(filas, ticker, foto, fecha_et(foto[0]["ingested_at"]))
    if manifiestos:
        filas.sort(key=lambda f: (f["ticker"], f["valid_from"], f["figi"] or ""))
        almacen.escribir(LLAVE_TABLA, a_parquet(filas, ESQUEMA_IDENTIDAD), "application/vnd.apache.parquet")
    vigentes = [f for f in filas if f["valid_to"] == ABIERTO and not f["es_control"]]
    resumen = {
        "ejecutado": ahora.isoformat(timespec="seconds"),
        "tabla": "identidad_valores",
        "reconstruir": reconstruir,
        "manifiestos_procesados": manifiestos,
        "errores": errores,
        "filas": len(filas),
        "tickers_vigentes": len({f["ticker"] for f in vigentes}),
        "sin_mapeo": sorted(f["ticker"] for f in vigentes if f["estado"] == "sin_mapeo"),
        "cambios": cambios,
    }
    if manifiestos or errores:
        almacen.escribir(f"silver/_calidad/fecha={ahora:%Y-%m-%d}/{ahora:%H%M%S}Z_identidad.json",
                         json.dumps(resumen, ensure_ascii=False, default=str, indent=1).encode("utf-8"), "application/json")
    almacen.escribir(LLAVE_ESTADO, json.dumps({"procesado_hasta": max_ingesta, "actualizado": resumen["ejecutado"]})
                     .encode("utf-8"), "application/json")
    if any(c["dura"] for c in cambios):
        log.warning("cambios de identidad: %s", json.dumps([c for c in cambios if c["dura"]], ensure_ascii=False))
    return resumen
