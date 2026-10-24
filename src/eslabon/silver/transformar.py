"""Transformación bronze -> silver (Parquet tipado) con pyarrow.

Tablas (llave entre corchetes):

- `silver/barras_diarias/fuente=<f>/anio=<AAAA>/datos.parquet`  [ticker, fecha de sesión]
  `ticker, fecha, apertura, maximo, minimo, cierre, volumen, num_operaciones, vwap` (crudos, SIN ajuste)
  + `ingested_at, sha256_origen, archivo_origen` (procedencia: de qué objeto de bronze salió cada fila).
- `silver/acciones_corporativas/fuente=<f>/anio=<AAAA del ex>/datos.parquet`  [ticker, fecha_ex, tipo]
  `ticker, fecha_ex, tipo, factor_split, dividendo, fecha_registro, fecha_pago, id_fuente, detalle,
  fecha_ex_es_sesion` + procedencia.

- **Correcciones manuales** (`silver.correcciones`, origen `config/correcciones_precios.json`, en la Lambda
  `silver/_config/correcciones_precios.json`): `acciones_corporativas/fuente=manual/...` (splits faltantes con evidencia)
  y `silver/barras_dudosas/fuente=<f>/anio=<AAAA>/datos.parquet` [ticker, fecha] (cierres imposibles: se marcan,
  nunca se corrige el precio). Se regeneran completas en cada corrida.

`fuente` y `anio` van en la ruta (particiones estilo Hive: Athena con partition projection, DuckDB con
`hive_partitioning`), no dentro del archivo.

Reglas:
- **Crudo intacto:** antes de parsear se verifica el sha256 del crudo contra su manifiesto; si no coincide, el objeto
  se reporta como error y no entra.
- **Calendario:** una barra en un día sin sesión XNYS se rechaza (y se cuenta en el reporte de calidad). Las
  acciones corporativas con ex en día sin sesión no se tiran: se marcan `fecha_ex_es_sesion = false`.
- **Deduplicación:** por llave gana la observación con `ingested_at` más reciente (bronze guarda todas: el historial
  de correcciones vive allá, point-in-time).
- **Incremental e idempotente:** procesa los manifiestos con fecha de ingesta >= la marca guardada (re-procesa el día
  de la marca) y fusiona con las particiones existentes; correrlo dos veces da el mismo resultado.
  `reconstruir=True` ignora la marca y las particiones existentes (silver se regenera desde bronze).
- **Cobertura de fuentes** (`cobertura_fuentes` en el reporte de calidad): qué años de `barras_diarias` tienen una
  sola fuente. Antes de 2016 solo existe Tiingo (Alpaca empieza en 2016): esas filas **no están cuadradas** contra
  otra fuente y nadie debe tratarlas como si lo estuvieran (L-014 vale solo donde hay dos fuentes). Para los años
  tocados en la corrida también lista los tickers que solo tiene una fuente.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import logging
from collections import defaultdict
from typing import Callable

import pyarrow as pa
import pyarrow.parquet as pq

from eslabon.conectores.comun import bronze
from eslabon.conectores.comun.fechas import fecha_et
from eslabon.escritores import Escritor
from eslabon.silver import correcciones as corr
from eslabon.silver import parseo
from eslabon.silver.calendario import Calendario

log = logging.getLogger("eslabon.silver")

PROCEDENCIA = [
    ("ingested_at", pa.timestamp("ms", tz="UTC")),
    ("sha256_origen", pa.string()),
    ("archivo_origen", pa.string()),
]
ESQUEMA_BARRAS = pa.schema([
    ("ticker", pa.string()), ("fecha", pa.date32()),
    ("apertura", pa.float64()), ("maximo", pa.float64()), ("minimo", pa.float64()), ("cierre", pa.float64()),
    ("volumen", pa.int64()), ("num_operaciones", pa.int64()), ("vwap", pa.float64()),
    *PROCEDENCIA,
])
ESQUEMA_ACCIONES = pa.schema([
    ("ticker", pa.string()), ("fecha_ex", pa.date32()), ("tipo", pa.string()),
    ("factor_split", pa.float64()), ("dividendo", pa.float64()),
    ("fecha_registro", pa.date32()), ("fecha_pago", pa.date32()), ("id_fuente", pa.string()),
    ("detalle", pa.string()), ("fecha_ex_es_sesion", pa.bool_()),
    *PROCEDENCIA,
])
TABLAS = {
    "barras_diarias": (ESQUEMA_BARRAS, ("ticker", "fecha"), "fecha"),
    "acciones_corporativas": (ESQUEMA_ACCIONES, ("ticker", "fecha_ex", "tipo"), "fecha_ex"),
}
LLAVE_ESTADO = "silver/_estado/transformacion.json"
MAX_MUESTRAS = 20
ANIO_INICIO_ALPACA = 2016  # Alpaca (SIP) no tiene barras antes de 2016: antes, Tiingo es fuente única


def llave_particion(tabla: str, fuente: str, anio: int) -> str:
    return f"silver/{tabla}/fuente={fuente}/anio={anio}/datos.parquet"


def _instante(texto: str) -> dt.datetime:
    return dt.datetime.fromisoformat(texto.replace("Z", "+00:00")).astimezone(dt.timezone.utc)


# La capa de pyarrow de la Lambda no trae zstd (falló el 2026-10-22); snappy viene en cualquier build.
COMPRESION = "zstd" if pa.Codec.is_available("zstd") else "snappy"


def a_parquet(filas: list[dict], esquema: pa.Schema) -> bytes:
    tabla = pa.Table.from_pylist(filas, schema=esquema)
    buf = io.BytesIO()
    pq.write_table(tabla, buf, compression=COMPRESION)
    return buf.getvalue()


def de_parquet(contenido: bytes) -> list[dict]:
    return pq.read_table(io.BytesIO(contenido)).to_pylist()


def _fusionar(existentes: list[dict], nuevas: list[dict], llave: tuple[str, ...]) -> list[dict]:
    mejor: dict[tuple, dict] = {}
    for f in [*existentes, *nuevas]:
        k = tuple(f[c] for c in llave)
        actual = mejor.get(k)
        if actual is None or (f["ingested_at"], f["sha256_origen"]) > (actual["ingested_at"], actual["sha256_origen"]):
            mejor[k] = f
    return [mejor[k] for k in sorted(mejor)]


def _fecha_ingesta(llave_manifiesto: str) -> str | None:
    for parte in llave_manifiesto.split("/"):
        if parte.startswith("fecha="):
            return parte[len("fecha="):]
    return None


def transformar(
    bronze_escritor: Escritor,
    almacen,
    calendario: Calendario,
    *,
    reloj: Callable[[], dt.datetime] | None = None,
    reconstruir: bool = False,
    desde: str | None = None,
    correcciones: list[dict] | None = None,
) -> dict:
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    ahora = reloj()
    hoy_et = fecha_et(ahora)
    previo = almacen.leer(LLAVE_ESTADO)
    estado = json.loads(previo.decode("utf-8")) if previo else {}
    desde_fecha = None if reconstruir else (desde or estado.get("procesado_hasta"))

    nuevas: dict[str, dict[tuple[str, int], list[dict]]] = {t: defaultdict(list) for t in TABLAS}
    errores: list[dict] = []
    manifiestos = 0
    max_ingesta = estado.get("procesado_hasta")
    for fuente, dataset in sorted(set(parseo.BARRAS) | set(parseo.ACCIONES)):
        for llave in bronze.listar_manifiestos_ok(bronze_escritor, fuente, dataset, desde_fecha):
            man = bronze.leer_manifiesto(bronze_escritor, llave)
            if not man.get("archivo") or man.get("error"):
                continue
            try:
                crudo = bronze.leer_crudo(bronze_escritor, man, verificar=True)
                prov = {"ingested_at": _instante(man["ingested_at"]), "sha256_origen": man["sha256"],
                        "archivo_origen": man["archivo"]}
                if (fuente, dataset) in parseo.BARRAS:
                    for f in parseo.filas_barras(fuente, dataset, man, crudo):
                        anio = f["fecha"].year if f["fecha"] else 0
                        nuevas["barras_diarias"][(fuente, anio)].append({**f, **prov})
                if (fuente, dataset) in parseo.ACCIONES:
                    for f in parseo.filas_acciones(fuente, dataset, man, crudo):
                        nuevas["acciones_corporativas"][(fuente, f["fecha_ex"].year)].append({**f, **prov})
            except Exception as e:
                errores.append({"manifiesto": llave, "error": f"{type(e).__name__}: {e}"[:300]})
                continue
            manifiestos += 1
            fi = _fecha_ingesta(llave)
            if fi and (max_ingesta is None or fi > max_ingesta):
                max_ingesta = fi

    # ------------------------------------------------------------ calendario y validación
    todas_fechas = [f["fecha"] for grupo in nuevas["barras_diarias"].values() for f in grupo if f["fecha"]]
    todas_fechas += [f["fecha_ex"] for grupo in nuevas["acciones_corporativas"].values() for f in grupo]
    sesiones = calendario.sesiones(min(todas_fechas), max(todas_fechas)) if todas_fechas else set()
    rechazos: dict[str, int] = defaultdict(int)
    muestras: list[dict] = []
    for clave, filas in list(nuevas["barras_diarias"].items()):
        buenas = []
        for f in filas:
            motivo = None
            if f["fecha"] is None or f["fecha"] > hoy_et:
                motivo = "fecha_invalida"
            elif f["fecha"] not in sesiones:
                motivo = "sin_sesion_xnys"
            elif f["cierre"] is None or f["cierre"] <= 0:
                motivo = "precio_invalido"
            if motivo:
                rechazos[f"{clave[0]}:{motivo}"] += 1
                if len(muestras) < MAX_MUESTRAS:
                    muestras.append({"fuente": clave[0], "ticker": f["ticker"], "fecha": str(f["fecha"]), "motivo": motivo})
            else:
                buenas.append(f)
        nuevas["barras_diarias"][clave] = buenas
    for filas in nuevas["acciones_corporativas"].values():
        for f in filas:
            f["fecha_ex_es_sesion"] = f["fecha_ex"] in sesiones

    # ------------------------------------------------------------ fusión y escritura
    particiones = []
    huecos: list[dict] = []
    for tabla, grupos in nuevas.items():
        esquema, llave, col_fecha = TABLAS[tabla]
        for (fuente, anio), filas in sorted(grupos.items()):
            if not filas:
                continue
            destino = llave_particion(tabla, fuente, anio)
            existente = None if reconstruir else almacen.leer(destino)
            fusion = _fusionar(de_parquet(existente) if existente else [], filas, llave)
            almacen.escribir(destino, a_parquet(fusion, esquema), "application/vnd.apache.parquet")
            particiones.append({"tabla": tabla, "particion": destino, "filas": len(fusion), "nuevas": len(filas),
                                "fuente": fuente, "anio": anio})
            if tabla == "barras_diarias":
                huecos += _huecos(fusion, calendario, fuente)

    resumen_correcciones = aplicar_correcciones(almacen, calendario, correcciones)

    resumen = {
        "ejecutado": ahora.isoformat(timespec="seconds"),
        "reconstruir": reconstruir,
        "desde_fecha_ingesta": desde_fecha,
        "manifiestos_procesados": manifiestos,
        "errores": errores,
        "rechazos": dict(rechazos),
        "muestras_rechazo": muestras,
        "particiones": particiones,
        "huecos": huecos[:MAX_MUESTRAS],
        "tickers_con_huecos": len(huecos),
        "cobertura_fuentes": cobertura_fuentes(almacen, {(p["fuente"], p["anio"]) for p in particiones
                                                         if p["tabla"] == "barras_diarias"}),
        "correcciones": resumen_correcciones,
    }
    almacen.escribir(f"silver/_calidad/fecha={ahora:%Y-%m-%d}/{ahora:%H%M%S}Z.json",
                     json.dumps(resumen, ensure_ascii=False, default=str, indent=1).encode("utf-8"), "application/json")
    almacen.escribir(LLAVE_ESTADO, json.dumps({"procesado_hasta": max_ingesta, "actualizado": resumen["ejecutado"]})
                     .encode("utf-8"), "application/json")
    log.info("silver %s", json.dumps({k: resumen[k] for k in ("manifiestos_procesados", "rechazos", "tickers_con_huecos")}))
    return resumen


def aplicar_correcciones(almacen, calendario: Calendario, correcciones: list[dict] | None = None) -> dict:
    """Escribe `acciones_corporativas/fuente=manual` y `barras_dudosas` desde las correcciones manuales.

    `correcciones=None` -> se leen de `silver/_config/correcciones_precios.json` (si no existe, no se toca nada y el
    reporte lo dice). Las particiones se regeneran completas; las que ya no tienen correcciones quedan vacías.
    También verifica que cada barra dudosa exista en `barras_diarias` (si no, es un error de captura de la corrección).
    """
    if correcciones is None:
        crudo = almacen.leer(corr.LLAVE_CONFIG)
        if crudo is None:
            return {"cargadas": False, "motivo": f"no existe {corr.LLAVE_CONFIG}"}
        correcciones = corr.cargar(crudo)
    fechas = [dt.date.fromisoformat(c["fecha"]) for c in correcciones]
    sesiones = calendario.sesiones(min(fechas), max(fechas)) if fechas else set()
    acciones = corr.filas_acciones_manuales(correcciones, sesiones)
    dudosas = corr.filas_dudosas(correcciones)
    escritas = []
    destinos = {llave_particion("acciones_corporativas", corr.FUENTE_MANUAL, a): (filas, ESQUEMA_ACCIONES)
                for a, filas in acciones.items()}
    destinos |= {llave_particion("barras_dudosas", f, a): (filas, corr.ESQUEMA_DUDOSAS) for (f, a), filas in dudosas.items()}
    previas = [k for k in almacen.listar("silver/acciones_corporativas/fuente=manual/") if k.endswith(".parquet")]
    previas += [k for k in almacen.listar("silver/barras_dudosas/") if k.endswith(".parquet")]
    for llave in previas:
        if llave not in destinos:  # corrección retirada: la partición queda vacía (no se borra nada)
            esquema = ESQUEMA_ACCIONES if "acciones_corporativas" in llave else corr.ESQUEMA_DUDOSAS
            destinos[llave] = ([], esquema)
    for llave, (filas, esquema) in sorted(destinos.items()):
        almacen.escribir(llave, a_parquet(filas, esquema), "application/vnd.apache.parquet")
        escritas.append({"particion": llave, "filas": len(filas)})
    sin_barra = []
    for (fuente, anio), filas in dudosas.items():
        contenido = almacen.leer(llave_particion("barras_diarias", fuente, anio))
        existentes = set()
        if contenido is not None:
            t = pq.read_table(io.BytesIO(contenido), columns=["ticker", "fecha"])
            existentes = set(zip(t.column("ticker").to_pylist(), t.column("fecha").to_pylist()))
        sin_barra += [f"{f['id_correccion']}:{f['ticker']}:{f['fecha']}" for f in filas
                      if (f["ticker"], f["fecha"]) not in existentes]
    return {
        "cargadas": True,
        "splits_manuales": sum(len(v) for v in acciones.values()),
        "barras_dudosas": sum(len(v) for v in dudosas.values()),
        "splits_en_dia_sin_sesion": [f"{f['id_fuente']}:{f['ticker']}:{f['fecha_ex']}" for v in acciones.values()
                                     for f in v if not f["fecha_ex_es_sesion"]],
        "dudosas_sin_barra": sin_barra,
        "particiones": escritas,
    }


def _huecos(filas: list[dict], calendario: Calendario, fuente: str) -> list[dict]:
    """Sesiones XNYS sin barra entre la primera y la última fecha de cada ticker (en la partición)."""
    por_ticker: dict[str, set] = defaultdict(set)
    for f in filas:
        por_ticker[f["ticker"]].add(f["fecha"])
    salida = []
    for t, fechas_t in sorted(por_ticker.items()):
        faltan = calendario.sesiones(min(fechas_t), max(fechas_t)) - fechas_t
        if faltan:
            salida.append({"fuente": fuente, "ticker": t, "sesiones_faltantes": len(faltan),
                           "ejemplos": [str(d) for d in sorted(faltan)[:5]]})
    return salida


def _tickers_particion(almacen, tabla: str, fuente: str, anio: int) -> set[str]:
    contenido = almacen.leer(llave_particion(tabla, fuente, anio))
    if contenido is None:
        return set()
    return set(pq.read_table(io.BytesIO(contenido), columns=["ticker"]).column("ticker").to_pylist())


def cobertura_fuentes(almacen, tocadas: set[tuple[str, int]]) -> dict:
    """Qué años de `barras_diarias` tienen una sola fuente (no cuadrables contra otra).

    - `anios`: {anio: [fuentes]} de TODAS las particiones existentes (solo lista llaves: barato).
    - `periodos_fuente_unica`: años con una sola fuente (p. ej. 2000-2015 solo Tiingo).
    - `tickers_fuente_unica`: para los años tocados en esta corrida que sí tienen dos fuentes, tickers que solo
      aparecen en una (p. ej. un ETF que Alpaca no tiene). Lee solo la columna `ticker`.
    """
    prefijo = "silver/barras_diarias/"
    anios: dict[int, set[str]] = defaultdict(set)
    for llave in almacen.listar(prefijo):
        partes = dict(p.split("=", 1) for p in llave[len(prefijo):].split("/") if "=" in p)
        if llave.endswith(".parquet") and "fuente" in partes and partes.get("anio", "").isdigit():
            anios[int(partes["anio"])].add(partes["fuente"])
    unica = [{"anio": a, "fuente": sorted(f)[0],
              "motivo": "antes de que exista Alpaca (2016)" if a < ANIO_INICIO_ALPACA else "falta la otra fuente"}
             for a, f in sorted(anios.items()) if len(f) == 1]
    tickers_unica: dict[str, dict[str, list[str]]] = {}
    for anio in sorted({a for _, a in tocadas}):
        if len(anios.get(anio, ())) < 2:
            continue
        por_fuente = {f: _tickers_particion(almacen, "barras_diarias", f, anio) for f in sorted(anios[anio])}
        solo = {}
        for f, t in por_fuente.items():
            otras = set().union(*(v for g, v in por_fuente.items() if g != f))
            if t - otras:
                solo[f] = sorted(t - otras)
        if solo:
            tickers_unica[str(anio)] = solo
    return {
        "anios": {str(a): sorted(f) for a, f in sorted(anios.items())},
        "periodos_fuente_unica": unica,
        "anios_fuente_unica": len(unica),
        "tickers_fuente_unica": tickers_unica,
        "nota": "Filas de periodos o tickers con fuente única NO están cuadradas contra otra fuente: no tratarlas "
                "como validadas (L-014 aplica solo donde hay dos fuentes).",
    }
