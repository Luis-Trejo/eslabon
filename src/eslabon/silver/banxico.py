"""Bronze (Banxico) -> silver `macro_diaria`: el FIX entra a la misma tabla que FRED, sin columnas nuevas.

    silver/macro_diaria/serie=SF43718/datos.parquet    FIX (fecha = determinación)
    silver/macro_diaria/serie=SF60653/datos.parquet    "para pagos" (fecha = fecha de liquidación); sirve de cuadre
    silver/_estado/banxico.json
    silver/_calidad/fecha=AAAA-MM-DD/<HHMMSS>Z_banxico.json

**Por qué encaja en `macro_diaria`:** la tabla ya separa la fecha del dato (`fecha`) de cuándo se conoció
(`realtime_start`), que es justo la distinción que pide el FIX, y se consulta igual que FRED: "qué se sabía el día D" =
`realtime_start <= D <= realtime_end`.

**Regla point-in-time (EVIDENCIA, banxico.org.mx/tipcamb/tipCamMIAction.do, notas 2/ a 4/, consultada 2026-11-01):** el
FIX de la fecha D se determina en D y Banxico lo da a conocer "a partir de las 12:00 horas"; se publica en el Diario
Oficial el día hábil bancario siguiente; y "para pagos" se usa el publicado el día hábil anterior.

- `SF43718`: `fecha` = D (determinación) y `realtime_start` = **día hábil bancario siguiente (publicación en el DOF)**, que
  es la siguiente fecha de la propia serie. Es el lado conservador: nunca adelanta un dato, aunque en la práctica se
  conozca desde las 12:00 CDMX de D (13:00-14:00 ET, antes del cierre de Nueva York). `REGLA_PUBLICACION` es el único lugar
  que cambiar si Kike prefiere D (ver PROPUESTA en docs/investigacion/21). La fila más reciente no tiene siguiente: se
  estima el siguiente día entre semana y se corrige en cuanto llega la fila real.
- `SF60653`: `realtime_start` = `fecha` (ya se conocía antes, pero nada se conoce antes de su propia fecha, L-021).

**Sin vintages:** la API solo da el valor de hoy. Una revisión anterior a nuestra primera observación es invisible (NO
VERIFICADO si existen). Desde la primera observación, si la API cambia un valor se cierra el tramo el día anterior a la
ingesta y se abre uno nuevo desde la ingesta (nunca se reescribe el pasado). Valores "N/E" no generan fila.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
from collections import defaultdict
from typing import Callable

from eslabon.conectores.comun import bronze
from eslabon.conectores.comun.fechas import fecha_et
from eslabon.escritores import Escritor
from eslabon.silver.macro import ABIERTO, ESQUEMA_MACRO, calidad_serie, llave_particion
from eslabon.silver.transformar import _fecha_ingesta, _instante, a_parquet, de_parquet

log = logging.getLogger("eslabon.silver.banxico")

FUENTE, DATASET = "banxico", "fix"
LLAVE_ESTADO = "silver/_estado/banxico.json"
REGLA_PUBLICACION = {"SF43718": "dia_habil_siguiente", "SF60653": "misma_fecha"}
_UN_DIA = dt.timedelta(days=1)


def _fecha_mx(texto: str) -> dt.date:
    """`DD/MM/AAAA` (formato de la API del SIE)."""
    return dt.datetime.strptime(texto.strip(), "%d/%m/%Y").date()


def _valor(texto) -> float | None:
    try:
        return float(str(texto).replace(",", ""))
    except (TypeError, ValueError):
        return None  # "N/E" = no existe


def filas_de_respuesta(manifiesto: dict, crudo: bytes) -> list[dict]:
    """Observaciones de una respuesta (solo series conocidas y con valor)."""
    datos = json.loads(crudo.decode("utf-8"))
    prov = {"ingested_at": _instante(manifiesto["ingested_at"]), "sha256_origen": manifiesto["sha256"],
            "archivo_origen": manifiesto["archivo"]}
    salida = []
    for s in datos["bmx"]["series"]:
        serie = str(s.get("idSerie"))
        if serie not in REGLA_PUBLICACION:
            continue
        for f in s.get("datos") or []:
            v = _valor(f["dato"])
            if v is not None:
                salida.append({"serie": serie, "fecha": _fecha_mx(f["fecha"]), "valor": v, **prov})
    return salida


def _siguiente_dia_semana(d: dt.date) -> dt.date:
    d += _UN_DIA
    while d.weekday() >= 5:
        d += _UN_DIA
    return d


def consolidar(serie: str, previas: list[dict], nuevas: list[dict]) -> tuple[list[dict], int]:
    """(filas, revisiones nuevas). Aplica las observaciones en orden de ingesta y luego la regla de publicación."""
    lineas: dict[dt.date, list[dict]] = defaultdict(list)
    for p in sorted(previas, key=lambda x: x["realtime_start"]):
        lineas[p["fecha"]].append(dict(p))
    revisiones = 0
    for o in sorted(nuevas, key=lambda x: x["ingested_at"]):
        linea = lineas[o["fecha"]]
        hoy = fecha_et(o["ingested_at"])
        vigente = linea[-1] if linea else None
        if vigente is None:
            linea.append({**o, "realtime_start": o["fecha"], "realtime_end": ABIERTO})
        elif vigente["valor"] != o["valor"]:
            revisiones += 1
            inicio = max(hoy, o["fecha"])
            if inicio <= vigente["realtime_start"]:  # se corrigió antes de que el valor anterior contara como conocido
                vigente.update({"valor": o["valor"], "ingested_at": o["ingested_at"], "sha256_origen": o["sha256_origen"],
                                "archivo_origen": o["archivo_origen"]})
                continue
            vigente["realtime_end"] = inicio - _UN_DIA
            linea.append({**o, "realtime_start": inicio, "realtime_end": ABIERTO})
    fechas = sorted(lineas)
    regla = REGLA_PUBLICACION[serie]
    for i, fecha in enumerate(fechas):
        primera = lineas[fecha][0]
        if regla == "misma_fecha":
            inicio = fecha
        else:
            inicio = fechas[i + 1] if i + 1 < len(fechas) else _siguiente_dia_semana(fecha)
        if len(lineas[fecha]) > 1:  # hay revisión: el primer tramo no puede encimarse con ella
            inicio = max(fecha, min(inicio, lineas[fecha][1]["realtime_start"] - _UN_DIA))
        primera["realtime_start"] = inicio
        if primera["realtime_end"] != ABIERTO:
            primera["realtime_end"] = max(primera["realtime_end"], inicio)
    return [f for fecha in fechas for f in lineas[fecha]], revisiones


def transformar_banxico(bronze_escritor: Escritor, almacen, *, reloj: Callable[[], dt.datetime] | None = None,
                        reconstruir: bool = False, desde: str | None = None) -> dict:
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    ahora = reloj()
    previo = almacen.leer(LLAVE_ESTADO)
    estado = json.loads(previo.decode("utf-8")) if previo else {}
    desde_fecha = None if reconstruir else (desde or estado.get("procesado_hasta"))
    nuevas: dict[str, list[dict]] = defaultdict(list)
    errores: list[dict] = []
    manifiestos, max_ingesta = 0, estado.get("procesado_hasta")
    for llave in bronze.listar_manifiestos_ok(bronze_escritor, FUENTE, DATASET, desde_fecha):
        man = bronze.leer_manifiesto(bronze_escritor, llave)
        if not man.get("archivo") or man.get("error"):
            continue
        try:
            for f in filas_de_respuesta(man, bronze.leer_crudo(bronze_escritor, man, verificar=True)):
                nuevas[f["serie"]].append(f)
        except Exception as e:
            errores.append({"manifiesto": llave, "error": f"{type(e).__name__}: {e}"[:300]})
            continue
        manifiestos += 1
        fi = _fecha_ingesta(llave)
        if fi and (max_ingesta is None or fi > max_ingesta):
            max_ingesta = fi
    series: dict[str, dict] = {}
    revisiones = 0
    for serie, filas in sorted(nuevas.items()):
        destino = llave_particion(serie)
        existente = None if reconstruir else almacen.leer(destino)
        previas = de_parquet(existente) if existente else []
        salida, rev = consolidar(serie, previas, filas)
        revisiones += rev
        almacen.escribir(destino, a_parquet(salida, ESQUEMA_MACRO), "application/vnd.apache.parquet")
        rezagos = [(f["realtime_start"] - f["fecha"]).days for f in salida]
        series[serie] = {"particion": destino, "observaciones_nuevas": len(filas), "revisiones_nuevas": rev,
                         "rezago_publicacion_max_dias": max(rezagos, default=0), **calidad_serie(salida)}
    resumen = {
        "ejecutado": ahora.isoformat(timespec="seconds"),
        "tabla": "macro_diaria",
        "reconstruir": reconstruir,
        "manifiestos_procesados": manifiestos,
        "errores": errores,
        "series": series,
        "revisiones": revisiones,
        "imposibles": sum(c["imposibles_conocidas_antes_de_su_fecha"] for c in series.values()),
    }
    if manifiestos or errores:
        almacen.escribir(f"silver/_calidad/fecha={ahora:%Y-%m-%d}/{ahora:%H%M%S}Z_banxico.json",
                         json.dumps(resumen, ensure_ascii=False, default=str, indent=1).encode("utf-8"), "application/json")
    almacen.escribir(LLAVE_ESTADO, json.dumps({"procesado_hasta": max_ingesta, "actualizado": resumen["ejecutado"]})
                     .encode("utf-8"), "application/json")
    log.info("banxico %s", json.dumps({k: resumen[k] for k in ("manifiestos_procesados", "revisiones", "imposibles")}))
    return resumen
