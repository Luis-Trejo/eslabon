"""Correcciones manuales de precios (`config/correcciones_precios.json`) y cómo las aplica silver.

Origen: la revisión de los 59 saltos > 25 % de Tiingo antes de 2016 (`docs/investigacion/18-saltos-pre2016.md`).
Cada corrección trae evidencia (URL + fecha), autor y fecha de registro; nunca se borra (se marca `retirada`).

Tipos:
- `split_faltante`: silver agrega una acción corporativa con **fuente `manual`** en
  `silver/acciones_corporativas/fuente=manual/anio=<AAAA>/datos.parquet` (mismo esquema que las demás fuentes). Si la
  fuente original registró el mismo evento de otra forma (p. ej. Tiingo trató la Clase C de Google como dividendo en
  efectivo), la corrección lo dice en `reclasifica` y el consumidor que use `manual` debe ignorar esa fila (no sumar
  las dos): `dividendos_reclasificados()` da la lista.
- `cierre_erroneo`: silver **no toca el precio** (nunca se inventa uno): marca la barra en la tabla aparte
  `silver/barras_dudosas/fuente=<f>/anio=<AAAA>/datos.parquet`. Quien calcule rendimientos debe saltarse esas barras
  (el rendimiento se mide contra la última barra no dudosa): `rendimientos_corregidos()`.
- `extremo_erroneo`: el **cierre es bueno** pero el máximo o el mínimo de la barra es imposible (p. ej. una operación
  fuera de escala el día de un split). Lleva `campo` = `"maximo"` o `"minimo"`. Silver tampoco toca el precio: registra
  la barra en `barras_dudosas` con `tipo=extremo_erroneo` y `campo`, pero `barras_dudosas()` NO la devuelve (el cierre
  sirve para rendimientos). Quien dibuje velas (el exportador del front) toma ese extremo de la **otra fuente** si existe
  y cuadra (mismo cierre a < 0.5 % y el extremo dentro de lo posible); si no, lo recorta al cuerpo
  (`max(o, c)` / `min(o, c)`) y lo marca. Nunca se inventa un precio: no lleva valor sustituto. `extremos_erroneos()`
  da la lista.

Silver regenera completas estas particiones en cada corrida (son pocas filas): si una corrección se retira, su
partición queda vacía. En la Lambda el archivo se lee de `silver/_config/correcciones_precios.json` (lo sube quien
despliega); localmente se puede pasar la lista directo a `transformar(..., correcciones=...)`.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json

import pyarrow as pa

LLAVE_CONFIG = "silver/_config/correcciones_precios.json"
TIPOS = ("split_faltante", "cierre_erroneo", "extremo_erroneo")
TIPOS_DUDOSAS = ("cierre_erroneo", "extremo_erroneo")
CAMPOS_EXTREMO = ("maximo", "minimo")
PRECIOS_PROHIBIDOS = ("cierre", "precio", "cierre_sustituto", "valor", "valor_sustituto", "maximo", "minimo",
                      "maximo_sustituto", "minimo_sustituto")
FUENTE_MANUAL = "manual"
ARCHIVO = "config/correcciones_precios.json"

ESQUEMA_DUDOSAS = pa.schema([
    ("ticker", pa.string()), ("fecha", pa.date32()), ("motivo", pa.string()), ("id_correccion", pa.string()),
    ("evidencia", pa.string()), ("registrado", pa.date32()),
    ("tipo", pa.string()), ("campo", pa.string()),  # cierre_erroneo (campo nulo) | extremo_erroneo (maximo/minimo)
    ("ingested_at", pa.timestamp("ms", tz="UTC")), ("sha256_origen", pa.string()), ("archivo_origen", pa.string()),
])


class CorreccionInvalida(ValueError):
    pass


def _fecha(x, campo: str, cid: str) -> dt.date:
    try:
        return dt.date.fromisoformat(str(x))
    except (TypeError, ValueError):
        raise CorreccionInvalida(f"{cid}: '{campo}' no es fecha AAAA-MM-DD: {x!r}") from None


def validar(c: dict) -> dict:
    cid = str(c.get("id") or "?")
    for campo in ("id", "ticker", "fecha", "tipo", "fuente_afectada", "motivo", "evidencia", "autor", "registrado",
                  "estado"):
        if c.get(campo) in (None, "", []):
            raise CorreccionInvalida(f"{cid}: falta '{campo}'")
    if c["tipo"] not in TIPOS:
        raise CorreccionInvalida(f"{cid}: tipo desconocido {c['tipo']!r} (válidos: {', '.join(TIPOS)})")
    _fecha(c["fecha"], "fecha", cid)
    _fecha(c["registrado"], "registrado", cid)
    for e in c["evidencia"]:
        if not e.get("url") or not e.get("fecha"):
            raise CorreccionInvalida(f"{cid}: cada evidencia necesita 'url' y 'fecha'")
    if c["tipo"] == "split_faltante":
        f = c.get("factor_split")
        if not isinstance(f, (int, float)) or f <= 0 or f == 1:
            raise CorreccionInvalida(f"{cid}: split_faltante necesita factor_split > 0 y distinto de 1")
    if c["tipo"] == "cierre_erroneo" and any(k in c for k in ("cierre", "precio", "cierre_sustituto")):
        raise CorreccionInvalida(f"{cid}: cierre_erroneo no lleva precio sustituto (nunca se inventa un precio)")
    if c["tipo"] == "extremo_erroneo":
        if c.get("campo") not in CAMPOS_EXTREMO:
            raise CorreccionInvalida(f"{cid}: extremo_erroneo necesita 'campo' = 'maximo' o 'minimo'")
        if any(k in c for k in PRECIOS_PROHIBIDOS):
            raise CorreccionInvalida(f"{cid}: extremo_erroneo no lleva precio sustituto (nunca se inventa un precio)")
    elif "campo" in c:
        raise CorreccionInvalida(f"{cid}: 'campo' solo aplica a extremo_erroneo")
    return c


def cargar(contenido) -> list[dict]:
    """Acepta bytes/str (JSON) o dict ya parseado; devuelve las correcciones vigentes (no retiradas), validadas."""
    if isinstance(contenido, (bytes, str)):
        contenido = json.loads(contenido)
    lista = contenido.get("correcciones", []) if isinstance(contenido, dict) else list(contenido)
    vistas: set[str] = set()
    salida = []
    for c in lista:
        validar(c)
        if c["id"] in vistas:
            raise CorreccionInvalida(f"id repetido: {c['id']}")
        vistas.add(c["id"])
        if c["estado"] != "retirada":
            salida.append(c)
    return salida


def _procedencia(c: dict) -> dict:
    canonico = json.dumps(c, sort_keys=True, ensure_ascii=False).encode("utf-8")
    registrado = dt.date.fromisoformat(c["registrado"])
    return {"ingested_at": dt.datetime(registrado.year, registrado.month, registrado.day, tzinfo=dt.timezone.utc),
            "sha256_origen": hashlib.sha256(canonico).hexdigest(), "archivo_origen": f"{ARCHIVO}#{c['id']}"}


def _ticker(t: str) -> str:
    return str(t).strip().upper().replace("-", ".")


def filas_acciones_manuales(correcciones: list[dict], sesiones: set | None = None) -> dict[int, list[dict]]:
    """{anio: filas} con el esquema de `acciones_corporativas` (fuente=manual) para los splits faltantes."""
    por_anio: dict[int, list[dict]] = {}
    for c in correcciones:
        if c["tipo"] != "split_faltante":
            continue
        fecha = dt.date.fromisoformat(c["fecha"])
        factor = float(c["factor_split"])
        detalle = {"motivo": c["motivo"], "evidencia": c["evidencia"], "autor": c["autor"],
                   "registrado": c["registrado"], "estado": c["estado"], "fuente_afectada": c["fuente_afectada"]}
        if c.get("reclasifica"):
            detalle["reclasifica"] = c["reclasifica"]
        por_anio.setdefault(fecha.year, []).append({
            "ticker": _ticker(c["ticker"]), "fecha_ex": fecha, "tipo": "split" if factor > 1 else "split_inverso",
            "factor_split": factor, "dividendo": 0.0, "fecha_registro": None, "fecha_pago": None,
            "id_fuente": c["id"], "detalle": json.dumps(detalle, ensure_ascii=False, sort_keys=True),
            "fecha_ex_es_sesion": (fecha in sesiones) if sesiones is not None else None,
            **_procedencia(c),
        })
    return {a: sorted(v, key=lambda f: (f["ticker"], f["fecha_ex"])) for a, v in por_anio.items()}


def filas_dudosas(correcciones: list[dict]) -> dict[tuple[str, int], list[dict]]:
    """{(fuente, anio): filas} de `barras_dudosas` para los cierres y extremos erróneos (columnas `tipo` y `campo`)."""
    salida: dict[tuple[str, int], list[dict]] = {}
    for c in correcciones:
        if c["tipo"] not in TIPOS_DUDOSAS:
            continue
        fecha = dt.date.fromisoformat(c["fecha"])
        salida.setdefault((c["fuente_afectada"], fecha.year), []).append({
            "ticker": _ticker(c["ticker"]), "fecha": fecha, "motivo": c["motivo"], "id_correccion": c["id"],
            "evidencia": json.dumps(c["evidencia"], ensure_ascii=False, sort_keys=True),
            "registrado": dt.date.fromisoformat(c["registrado"]), "tipo": c["tipo"], "campo": c.get("campo"),
            **_procedencia(c),
        })
    return {k: sorted(v, key=lambda f: (f["ticker"], f["fecha"], f["id_correccion"])) for k, v in salida.items()}


def dividendos_reclasificados(correcciones: list[dict]) -> set[tuple[str, str, dt.date]]:
    """(fuente, ticker, fecha_ex) de dividendos que una corrección convirtió en split: no sumarlos además del split."""
    return {(c["reclasifica"]["fuente"], _ticker(c["ticker"]), dt.date.fromisoformat(c["reclasifica"]["fecha_ex"]))
            for c in correcciones if c["tipo"] == "split_faltante" and c.get("reclasifica")}


def splits_manuales(correcciones: list[dict], fuente: str | None = None) -> dict[tuple[str, dt.date], float]:
    """{(ticker, fecha_ex): factor} de los splits faltantes (opcionalmente solo los que corrigen a `fuente`)."""
    return {(_ticker(c["ticker"]), dt.date.fromisoformat(c["fecha"])): float(c["factor_split"])
            for c in correcciones if c["tipo"] == "split_faltante" and (fuente is None or c["fuente_afectada"] == fuente)}


def barras_dudosas(correcciones: list[dict], fuente: str | None = None) -> set[tuple[str, dt.date]]:
    """Barras con CIERRE imposible (se saltan en rendimientos). Los `extremo_erroneo` no entran: su cierre es bueno."""
    return {(_ticker(c["ticker"]), dt.date.fromisoformat(c["fecha"]))
            for c in correcciones if c["tipo"] == "cierre_erroneo" and (fuente is None or c["fuente_afectada"] == fuente)}


def extremos_erroneos(correcciones: list[dict], fuente: str | None = None,
                      solo_aprobadas: bool = False) -> list[dict]:
    """Correcciones `extremo_erroneo` como [{id, fuente, ticker, fecha, campo}] (opcionalmente de una fuente)."""
    return [{"id": c["id"], "fuente": c["fuente_afectada"], "ticker": _ticker(c["ticker"]),
             "fecha": dt.date.fromisoformat(c["fecha"]), "campo": c["campo"]}
            for c in correcciones if c["tipo"] == "extremo_erroneo"
            and (fuente is None or c["fuente_afectada"] == fuente)
            and (not solo_aprobadas or c["estado"] == "aprobada")]


def rendimientos_corregidos(serie: list[tuple[dt.date, float]], splits: dict[dt.date, float] | None = None,
                            dudosas: set[dt.date] | None = None) -> list[dict]:
    """Rendimientos diarios de una serie CRUDA (un ticker) con splits y sin barras dudosas.

    - Las barras dudosas se saltan: el rendimiento de la siguiente barra buena se mide contra la última buena
      (`fecha_previa` lo dice; si el hueco abarca varias sesiones, el rendimiento es de varios días).
    - Un split con ex en (fecha_previa, fecha] multiplica el cierre de `fecha` (acciones nuevas por cada vieja).
    """
    splits, dudosas = splits or {}, dudosas or set()
    salida, previa = [], None
    for fecha, cierre in sorted(serie):
        if fecha in dudosas or cierre is None or cierre <= 0:
            continue
        if previa is not None:
            factor = 1.0
            for f_ex, s in splits.items():
                if previa[0] < f_ex <= fecha:
                    factor *= s
            salida.append({"fecha": fecha, "fecha_previa": previa[0], "factor": factor,
                           "rendimiento": cierre * factor / previa[1] - 1})
        previa = (fecha, cierre)
    return salida
