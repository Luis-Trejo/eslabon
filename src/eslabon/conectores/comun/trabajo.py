"""Trabajos reanudables (backfill por tandas y corrida diaria) con estado en bronze.

Un trabajo es una lista fija de *items* (p. ej. "barras diarias de estos 40 símbolos en 2019") que se ejecutan
página por página. Después de **cada página** se guarda el estado (append-only, igual que todo bronze):

    bronze/_estado/<fuente>/<trabajo>/<AAAAMMDDTHHMMSS>Z_<nnnn>.json

El estado vigente es el de llave mayor. Si la Lambda se queda sin tiempo, llega al límite de peticiones o la API
responde 429, el trabajo se detiene limpio y la siguiente invocación sigue desde el cursor (`page_token`) guardado.
Reintentar una página ya guardada no duplica crudos (índice por contenido en `comun.bronze`).

Errores:
- 4xx distinto de 429 (ticker inexistente, permiso): el item queda en `fallidos` y no se reintenta.
- 429: se detiene la tanda (`limitado`); el item sigue pendiente.
- Sin respuesta / 5xx tras los reintentos de `pedir`: cuenta un intento; a los `MAX_INTENTOS` el item queda fallido.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
from dataclasses import dataclass
from typing import Callable

from eslabon.conectores.comun.http import ErrorHTTP, SinTiempo
from eslabon.escritores import Escritor

PREFIJO_ESTADO = "bronze/_estado"
MAX_INTENTOS = 3
log = logging.getLogger("eslabon.trabajo")


@dataclass
class ResultadoPagina:
    siguiente: str | None  # cursor de la siguiente página; None = item terminado
    peticiones: int = 1


# ejecutar(item, cursor, secuencia) -> ResultadoPagina. `secuencia` numera las observaciones de la corrida.
EjecutarPagina = Callable[[dict, str | None, int], ResultadoPagina]


def prefijo_estado(fuente: str, trabajo: str) -> str:
    if not trabajo or "/" in trabajo or ".." in trabajo:
        raise ValueError(f"identificador de trabajo inválido: {trabajo!r}")
    return f"{PREFIJO_ESTADO}/{fuente}/{trabajo}/"


def cargar_estado(escritor: Escritor, fuente: str, trabajo: str) -> dict | None:
    llaves = [k for k in escritor.listar(prefijo_estado(fuente, trabajo)) if k.endswith(".json")]
    if not llaves:
        return None
    crudo = escritor.leer(max(llaves))
    return json.loads(crudo.decode("utf-8")) if crudo else None


def _iso(ahora: dt.datetime) -> str:
    return ahora.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class Trabajo:
    def __init__(
        self,
        escritor: Escritor,
        *,
        fuente: str,
        trabajo: str,
        items: list[dict],
        reloj: Callable[[], dt.datetime],
    ):
        self.escritor, self.fuente, self.id, self.reloj = escritor, fuente, trabajo, reloj
        previo = cargar_estado(escritor, fuente, trabajo)
        if previo is None:
            ids = [i["id"] for i in items]
            if len(ids) != len(set(ids)):
                raise ValueError("ids de items repetidos")
            ahora = _iso(reloj())
            self.estado = {
                "trabajo": trabajo,
                "fuente": fuente,
                "creado": ahora,
                "actualizado": ahora,
                "items": items,
                "hechos": [],
                "fallidos": {},
                "cursores": {},
                "intentos": {},
                "peticiones": 0,
                "invocaciones": 0,
                "completo": not items,
            }
            self.nuevo = True
        else:
            self.estado = previo  # el plan guardado manda: reanudar no cambia los items
            self.nuevo = False
        self._seq = 0

    # ------------------------------------------------------------------ consultas
    def pendientes(self) -> list[dict]:
        hechos, fallidos = set(self.estado["hechos"]), set(self.estado["fallidos"])
        return [i for i in self.estado["items"] if i["id"] not in hechos and i["id"] not in fallidos]

    def guardar(self) -> str:
        ahora = self.reloj()
        self.estado["actualizado"] = _iso(ahora)
        self.estado["completo"] = not self.pendientes()
        self._seq += 1
        llave = f"{prefijo_estado(self.fuente, self.id)}{ahora.astimezone(dt.timezone.utc):%Y%m%dT%H%M%S}Z_{self._seq:04d}.json"
        cuerpo = json.dumps(self.estado, ensure_ascii=False, sort_keys=True).encode("utf-8")
        return self.escritor.escribir_nuevo(llave, cuerpo, tipo_contenido="application/json")

    # ------------------------------------------------------------------ ejecución
    def correr(
        self,
        ejecutar: EjecutarPagina,
        *,
        puede_pedir: Callable[[dict], bool] = lambda item: True,
        secuencia_inicial: int = 0,
    ) -> dict:
        """Ejecuta items pendientes hasta terminar o detenerse. Regresa un resumen (sin datos)."""
        e = self.estado
        e["invocaciones"] += 1
        motivo = None
        secuencia = secuencia_inicial
        peticiones_tanda = 0
        if self.nuevo:
            self.guardar()  # el plan queda registrado antes de la primera petición
        for item in self.pendientes():
            iid = item["id"]
            while True:
                if not puede_pedir(item):
                    motivo = "cuota"
                    break
                secuencia += 1
                try:
                    r = ejecutar(item, e["cursores"].get(iid), secuencia)
                except SinTiempo:
                    motivo = "sin_tiempo"
                    break
                except ErrorHTTP as err:
                    peticiones_tanda += 1
                    e["peticiones"] += 1
                    if err.status == 429:
                        motivo = "limitado_429"
                        break
                    if err.status is not None and 400 <= err.status < 500:
                        e["fallidos"][iid] = f"HTTP {err.status}"
                        e["cursores"].pop(iid, None)
                        self.guardar()
                        break
                    if self._contar_intento(iid, f"{err}"):
                        break
                    continue
                except Exception as err:  # error inesperado (p. ej. respuesta que no es JSON)
                    if self._contar_intento(iid, f"{type(err).__name__}: {err}"):
                        break
                    continue
                peticiones_tanda += r.peticiones
                e["peticiones"] += r.peticiones
                if r.siguiente is None:
                    e["hechos"].append(iid)
                    e["cursores"].pop(iid, None)
                    self.guardar()
                    break
                e["cursores"][iid] = r.siguiente
                self.guardar()
            if motivo:
                break
        self.guardar()
        resumen = {
            "trabajo": self.id,
            "fuente": self.fuente,
            "completo": e["completo"],
            "detenido_por": motivo,
            "items": len(e["items"]),
            "hechos": len(e["hechos"]),
            "fallidos": dict(e["fallidos"]),
            "pendientes": len(self.pendientes()),
            "peticiones_tanda": peticiones_tanda,
            "peticiones_total": e["peticiones"],
            "secuencia_final": secuencia,
        }
        log.info("trabajo %s", json.dumps(resumen, ensure_ascii=False))
        return resumen

    def _contar_intento(self, iid: str, error: str) -> bool:
        """Suma un intento al item. Regresa True si ya agotó los intentos (queda fallido)."""
        e = self.estado
        e["intentos"][iid] = e["intentos"].get(iid, 0) + 1
        log.warning("item %s falló (%d/%d): %s", iid, e["intentos"][iid], MAX_INTENTOS, error)
        if e["intentos"][iid] >= MAX_INTENTOS:
            e["fallidos"][iid] = error[:300]
            e["cursores"].pop(iid, None)
            self.guardar()
            return True
        self.guardar()
        return False
