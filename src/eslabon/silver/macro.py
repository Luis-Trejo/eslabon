"""Bronze (FRED/ALFRED) -> silver `macro_diaria`: valores point-in-time por serie, fecha y periodo de tiempo real.

    silver/macro_diaria/serie=<ID>/datos.parquet       [serie, fecha, realtime_start]
    silver/_estado/macro.json
    silver/_calidad/fecha=AAAA-MM-DD/<HHMMSS>Z_macro.json

Columnas: `fecha, valor, realtime_start, realtime_end` (+ `serie` en la ruta) + procedencia (`ingested_at, sha256_origen,
archivo_origen`). `valor` NULL = FRED publicó "." (sin dato, p. ej. feriado). `realtime_end = 9999-12-31` = sigue
vigente. Consulta "qué se sabía el día D": `realtime_start <= D AND D <= realtime_end`.

Cómo se juntan las observaciones (cada respuesta de FRED es una foto de lo que se sabía cuando se pidió):

1. Cada fila es un tramo [realtime_start, realtime_end] con un valor. Un tramo **abierto** (fin 9999-12-31, o la foto
   diaria que llega hasta su propia fecha) solo prueba lo que se sabía hasta el día de la ingesta: se recorta ahí.
2. Se "pinta" en orden de ingesta: en un traslape gana la observación más reciente (bronze guarda todas).
3. Un tramo abierto sigue vigente hasta el siguiente tramo conocido (lo último que sabíamos), y el último tramo
   abierto vuelve a quedar abierto (9999-12-31). Tramos contiguos con el mismo valor se unen.

Es incremental (solo series con manifiestos nuevos, fusionando con lo que ya hay en silver) e idempotente.
Sin calendario XNYS: las series macro tienen su propio calendario (DFF incluye fines de semana).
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

log = logging.getLogger("eslabon.silver.macro")

FUENTE, DATASET = "fred", "observaciones"
ABIERTO = dt.date(9999, 12, 31)
# `serie` va en la ruta (partición estilo Hive, como `fuente`/`anio` en precios), no dentro del archivo.
ESQUEMA_MACRO = pa.schema([
    ("fecha", pa.date32()), ("valor", pa.float64()),
    ("realtime_start", pa.date32()), ("realtime_end", pa.date32()),
    *PROCEDENCIA,
])
LLAVE_ESTADO = "silver/_estado/macro.json"
_UN_DIA = dt.timedelta(days=1)


def llave_particion(serie: str) -> str:
    return f"silver/macro_diaria/serie={serie}/datos.parquet"


def _fecha(x) -> dt.date:
    return dt.date.fromisoformat(str(x)[:10])


def _valor(x) -> float | None:
    try:
        return None if x in (None, "", ".") else float(x)
    except (TypeError, ValueError):
        return None


def tramos_de_observacion(manifiesto: dict, crudo: bytes) -> list[dict]:
    """Filas de una respuesta de `series/observations` como tramos (con `abierto` y fin recortado)."""
    datos = json.loads(crudo.decode("utf-8"))
    serie = str(manifiesto["serie"])
    prov = {"ingested_at": _instante(manifiesto["ingested_at"]), "sha256_origen": manifiesto["sha256"],
            "archivo_origen": manifiesto["archivo"]}
    hoy = fecha_et(prov["ingested_at"])
    fin_ventana = _fecha(manifiesto["realtime"][1]) if manifiesto.get("realtime") else ABIERTO
    diario = manifiesto.get("fase") == "diario"
    salida = []
    for o in datos.get("observations") or []:
        fecha = _fecha(o["date"])
        rs, re = _fecha(o["realtime_start"]), _fecha(o["realtime_end"])
        if rs < fecha:
            # Nada se conoce antes de su propia fecha. ALFRED trae VIXCLS de días feriados fechado desde el día hábil
            # anterior (32 filas al 2026-10-23, L-021): se recorre al día del dato, nunca hacia atrás.
            log.warning("macro %s %s: realtime_start %s < fecha; se recorre a la fecha", serie, fecha, rs)
            rs, re = fecha, max(re, fecha)
        abierto = re == ABIERTO or (diario and re >= fin_ventana)
        salida.append({"serie": serie, "fecha": fecha, "valor": _valor(o.get("value")),
                       "realtime_start": rs, "realtime_end": max(rs, min(re, hoy)) if abierto else re,
                       "abierto": abierto, **prov})
    return salida


def _de_silver(fila: dict) -> dict:
    """Una fila ya guardada vuelve a ser tramo: si está abierta, se recorta a su día de ingesta."""
    f = dict(fila)
    f["abierto"] = f["realtime_end"] == ABIERTO
    if f["abierto"]:
        f["realtime_end"] = max(f["realtime_start"], fecha_et(f["ingested_at"]))
    return f


def pintar(tramos: list[dict]) -> list[dict]:
    """Línea de tiempo real de UNA (serie, fecha): gana lo más reciente; abiertos se extienden; iguales se unen."""
    linea: list[dict] = []
    for s in sorted(tramos, key=lambda t: (t["ingested_at"], t["sha256_origen"], t["realtime_start"])):
        nueva = []
        for x in linea:
            if x["realtime_end"] < s["realtime_start"] or x["realtime_start"] > s["realtime_end"]:
                nueva.append(x)
                continue
            if x["realtime_start"] < s["realtime_start"]:
                nueva.append({**x, "realtime_end": s["realtime_start"] - _UN_DIA, "abierto": False})
            if x["realtime_end"] > s["realtime_end"]:
                nueva.append({**x, "realtime_start": s["realtime_end"] + _UN_DIA})
        nueva.append(dict(s))
        linea = sorted(nueva, key=lambda t: t["realtime_start"])
    # Abiertos: vigentes hasta el siguiente tramo conocido.
    for a, b in zip(linea, linea[1:]):
        if a["abierto"] and a["realtime_end"] < b["realtime_start"] - _UN_DIA:
            a["realtime_end"] = b["realtime_start"] - _UN_DIA
    unidos: list[dict] = []
    for x in linea:
        u = unidos[-1] if unidos else None
        if u is not None and u["valor"] == x["valor"] and u["realtime_end"] + _UN_DIA == x["realtime_start"]:
            u["realtime_end"], u["abierto"] = x["realtime_end"], x["abierto"]
        else:
            unidos.append(dict(x))
    if unidos and unidos[-1]["abierto"]:
        unidos[-1]["realtime_end"] = ABIERTO
    return unidos


def consolidar(tramos: list[dict]) -> list[dict]:
    por_fecha: dict[tuple, list[dict]] = defaultdict(list)
    for t in tramos:
        por_fecha[(t["serie"], t["fecha"])].append(t)
    filas = []
    for k in sorted(por_fecha):
        for t in pintar(por_fecha[k]):
            t.pop("abierto", None)
            filas.append(t)
    return filas


def calidad_serie(filas: list[dict]) -> dict:
    """Cuadre contra sí misma: revisiones, vintages y filas imposibles (conocidas antes de su fecha)."""
    valores: dict[dt.date, set] = defaultdict(set)
    for f in filas:
        if f["valor"] is not None:
            valores[f["fecha"]].add(f["valor"])
    fechas = sorted({f["fecha"] for f in filas})
    vigentes = [f for f in filas if f["realtime_end"] == ABIERTO]
    return {
        "filas": len(filas),
        "fechas": len(fechas),
        "primera_fecha": str(fechas[0]) if fechas else None,
        "ultima_fecha": str(fechas[-1]) if fechas else None,
        "vigentes": len(vigentes),
        "vigentes_sin_valor": sum(1 for f in vigentes if f["valor"] is None),
        "fechas_revisadas": sum(1 for v in valores.values() if len(v) > 1),
        "inicios_tiempo_real_distintos": len({f["realtime_start"] for f in filas}),
        "primer_realtime_start": str(min(f["realtime_start"] for f in filas)) if filas else None,
        # Un valor no puede conocerse antes de su fecha: debe ser 0 (si no, hay look-ahead en la fuente o en nosotros).
        "imposibles_conocidas_antes_de_su_fecha": sum(1 for f in filas if f["realtime_start"] < f["fecha"]),
        "fechas_sin_vigente": len(set(fechas) - {f["fecha"] for f in vigentes}),
    }


def transformar_macro(bronze_escritor: Escritor, almacen, *, reloj: Callable[[], dt.datetime] | None = None,
                      reconstruir: bool = False, desde: str | None = None) -> dict:
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    ahora = reloj()
    previo = almacen.leer(LLAVE_ESTADO)
    estado = json.loads(previo.decode("utf-8")) if previo else {}
    desde_fecha = None if reconstruir else (desde or estado.get("procesado_hasta"))
    nuevos: dict[str, list[dict]] = defaultdict(list)
    errores: list[dict] = []
    manifiestos = 0
    max_ingesta = estado.get("procesado_hasta")
    for llave in bronze.listar_manifiestos_ok(bronze_escritor, FUENTE, DATASET, desde_fecha):
        man = bronze.leer_manifiesto(bronze_escritor, llave)
        if not man.get("archivo") or man.get("error"):
            continue
        try:
            crudo = bronze.leer_crudo(bronze_escritor, man, verificar=True)
            nuevos[str(man["serie"])].extend(tramos_de_observacion(man, crudo))
        except Exception as e:
            errores.append({"manifiesto": llave, "error": f"{type(e).__name__}: {e}"[:300]})
            continue
        manifiestos += 1
        fi = _fecha_ingesta(llave)
        if fi and (max_ingesta is None or fi > max_ingesta):
            max_ingesta = fi

    series: dict[str, dict] = {}
    for serie, tramos in sorted(nuevos.items()):
        destino = llave_particion(serie)
        existente = None if reconstruir else almacen.leer(destino)
        previos = [_de_silver({**f, "serie": serie}) for f in de_parquet(existente)] if existente else []
        filas = consolidar(previos + tramos)
        almacen.escribir(destino, a_parquet(filas, ESQUEMA_MACRO), "application/vnd.apache.parquet")
        series[serie] = {"particion": destino, "tramos_nuevos": len(tramos), **calidad_serie(filas)}

    resumen = {
        "ejecutado": ahora.isoformat(timespec="seconds"),
        "tabla": "macro_diaria",
        "reconstruir": reconstruir,
        "desde_fecha_ingesta": desde_fecha,
        "manifiestos_procesados": manifiestos,
        "errores": errores,
        "series": series,
        "series_con_revisiones": sorted(s for s, c in series.items() if c["fechas_revisadas"]),
        "imposibles": sum(c["imposibles_conocidas_antes_de_su_fecha"] for c in series.values()),
    }
    if manifiestos or errores:
        almacen.escribir(f"silver/_calidad/fecha={ahora:%Y-%m-%d}/{ahora:%H%M%S}Z_macro.json",
                         json.dumps(resumen, ensure_ascii=False, default=str, indent=1).encode("utf-8"),
                         "application/json")
    almacen.escribir(LLAVE_ESTADO, json.dumps({"procesado_hasta": max_ingesta, "actualizado": resumen["ejecutado"]})
                     .encode("utf-8"), "application/json")
    log.info("macro %s", json.dumps({k: resumen[k] for k in ("manifiestos_procesados", "imposibles")}))
    return resumen
