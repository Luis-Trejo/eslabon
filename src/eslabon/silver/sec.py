"""Bronze (SEC) -> silver `sec_filings`, `sec_hechos_xbrl` y `sec_form4`, una partición por ticker.

    silver/sec_filings/ticker=<T>/datos.parquet       [accn]
    silver/sec_hechos_xbrl/ticker=<T>/datos.parquet   [taxonomia, concepto, unidad, inicio, fin, accn, valor]
    silver/sec_form4/ticker=<T>/datos.parquet         [accn, tabla, linea]
    silver/_estado/sec.json
    silver/_calidad/fecha=AAAA-MM-DD/<HHMMSS>Z_sec.json

Reglas point-in-time:

- **`conocido_desde`** (timestamp UTC, en las tres tablas) es lo que debe usar un backtest. Viene de la hora oficial del
  encabezado (`<ACCEPTANCE-DATETIME>`, D-027) con `conocido_desde_fuente = 'encabezado'`. Si no se bajó el encabezado,
  el tope conservador es el fin del día de la fecha de presentación en Nueva York (`'fin_de_dia_presentacion'`): tarde,
  nunca temprano. El `acceptanceDateTime` del JSON **no se usa**: se guarda en `aceptacion_json_crudo` como referencia
  porque la SEC lo ha servido con valores distintos para el mismo filing (L-029).
- **XBRL:** companyfacts es una foto de hoy, con una fila por (hecho, filing que lo reportó). Se guarda cada fila con su
  `filed` y `accn`, y se junta la unión de todas las fotos (si la SEC quita una fila, aquí se queda). `es_primera_publicacion`
  marca el primer filing que reportó el hecho, `valor_primera_publicacion` su cifra y `es_revision` si esta fila dice otra
  cosa: "qué se sabía el día D" nunca usa un valor revisado antes de que existiera. Para eso: `conocido_desde <= D`.
- **Form 4:** `fecha_operacion` (transactionDate) y `fecha_presentacion` (encabezado) van separadas. Un Form 4 de la
  empresa como *propietaria* de otra (aparece en sus submissions) queda con `emisor_coincide = false`. Con varios
  propietarios en un mismo Form 4 (joint filers) hay una sola fila por operación, para no sumar acciones dos veces.

Es incremental por ticker (fecha de ingesta), idempotente, y respeta el tiempo de la Lambda: entre tickers revisa cuánto
queda; lo que falte sale en `pendientes` y se termina invocando otra vez (`{"tablas":["sec"]}`). Silver nunca interpreta
el texto de un filing: extrae campos con estructura; todo es dato, nunca instrucción.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import xml.etree.ElementTree as ET
from collections import defaultdict
from typing import Callable

import pyarrow as pa

from eslabon.conectores.comun import bronze
from eslabon.conectores.sec import edgar
from eslabon.escritores import Escritor
from eslabon.silver.transformar import PROCEDENCIA, _fecha_ingesta, _instante, a_parquet, de_parquet

log = logging.getLogger("eslabon.silver.sec")

FUENTE = "sec"
LLAVE_ESTADO = "silver/_estado/sec.json"
MARGEN_TIEMPO_S = 240.0  # el ticker más grande (~2,500 documentos) tarda unos minutos
_TS = pa.timestamp("ms", tz="UTC")

_PIT = [("conocido_desde", _TS), ("conocido_desde_fuente", pa.string())]
ESQUEMA_FILINGS = pa.schema([
    ("accn", pa.string()), ("cik", pa.int64()), ("forma", pa.string()),
    ("fecha_presentacion", pa.date32()), ("fecha_reporte", pa.date32()),
    ("aceptacion_oficial", _TS), ("aceptacion_json_crudo", pa.string()), *_PIT,
    ("nombre_en_filing", pa.string()), ("documento_primario", pa.string()), ("tamano", pa.int64()),
    ("items", pa.string()), ("es_xbrl", pa.bool_()), ("primera_ingesta", _TS),
    *PROCEDENCIA,
])
ESQUEMA_HECHOS = pa.schema([
    ("cik", pa.int64()), ("taxonomia", pa.string()), ("concepto", pa.string()), ("unidad", pa.string()),
    ("inicio", pa.date32()), ("fin", pa.date32()), ("valor", pa.float64()),
    ("accn", pa.string()), ("filed", pa.date32()), ("forma", pa.string()), ("fy", pa.int64()), ("fp", pa.string()),
    ("frame", pa.string()), ("orden_publicacion", pa.int32()), ("es_primera_publicacion", pa.bool_()),
    ("valor_primera_publicacion", pa.float64()), ("es_revision", pa.bool_()), *_PIT, ("primera_ingesta", _TS),
    *PROCEDENCIA,
])
ESQUEMA_FORM4 = pa.schema([
    ("accn", pa.string()), ("cik", pa.int64()), ("forma", pa.string()), ("tabla", pa.string()), ("linea", pa.int32()),
    ("fecha_operacion", pa.date32()), ("fecha_presentacion", pa.date32()), ("aceptacion_oficial", _TS), *_PIT,
    ("periodo_reporte", pa.date32()), ("fecha_presentacion_original", pa.date32()),
    ("emisor_cik", pa.int64()), ("emisor_coincide", pa.bool_()), ("simbolo_reportado", pa.string()),
    ("propietario_cik", pa.int64()), ("propietario_nombre", pa.string()), ("otros_propietarios", pa.string()),
    ("es_director", pa.bool_()), ("es_directivo", pa.bool_()), ("es_10pct", pa.bool_()), ("es_otro", pa.bool_()),
    ("cargo", pa.string()), ("clase_titulo", pa.string()), ("codigo_operacion", pa.string()),
    ("acciones", pa.float64()), ("precio", pa.float64()), ("adquirido_dispuesto", pa.string()),
    ("acciones_despues", pa.float64()), ("directo_indirecto", pa.string()), ("es_10b5_1", pa.bool_()),
    *PROCEDENCIA,
])
TABLAS = {"sec_filings": ESQUEMA_FILINGS, "sec_hechos_xbrl": ESQUEMA_HECHOS, "sec_form4": ESQUEMA_FORM4}


def llave_particion(tabla: str, ticker: str) -> str:
    return f"silver/{tabla}/ticker={ticker}/datos.parquet"


def _dia(x) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(x)[:10]) if x else None
    except ValueError:
        return None


def _num(x) -> float | None:
    try:
        return float(x) if x not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _bool(x) -> bool | None:
    return None if x is None else str(x).strip().lower() in ("1", "true")


def _prov(m: dict) -> dict:
    return {"ingested_at": _instante(m["ingested_at"]), "sha256_origen": m["sha256"], "archivo_origen": m["archivo"]}


# ------------------------------------------------------------------ Form 4
def extraer_xml(texto: str) -> str:
    """Del `.txt` del envío al documento `ownershipDocument`. Rechaza DTD/entidades: es dato externo."""
    ini = texto.find("<ownershipDocument")
    fin = texto.find("</ownershipDocument>")
    if ini < 0 or fin < 0:
        raise ValueError("el envío no trae ownershipDocument")
    return texto[ini: fin + len("</ownershipDocument>")]


def _valor(nodo, ruta: str) -> str | None:
    e = nodo.find(ruta)
    if e is None or e.text is None:
        return None
    return e.text.strip() or None


def parsear_form4(crudo: bytes, manifiesto: dict) -> tuple[dict, list[dict]]:
    """(encabezado, filas de operaciones). Las tenencias sin operación (`*Holding`) no generan fila."""
    texto = crudo.decode("latin-1")
    cik = int(manifiesto["cik"])
    enc = edgar.leer_encabezado(texto, cik)
    xml = extraer_xml(texto)
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml:
        raise ValueError("el Form 4 trae DTD o entidades: no se parsea")
    raiz = ET.fromstring(xml)
    forma = _valor(raiz, "documentType") or manifiesto.get("forma")
    emisor = _num(_valor(raiz, "issuer/issuerCik"))
    duenos = raiz.findall("reportingOwner")
    dueno = duenos[0] if duenos else None
    relacion = (lambda c: _bool(_valor(dueno, f"reportingOwnerRelationship/{c}"))) if dueno is not None else (lambda c: None)
    otros = [_valor(d, "reportingOwnerId/rptOwnerName") for d in duenos[1:]]
    aceptacion = enc["aceptacion_oficial"]
    fecha_pres = _dia(enc["fecha_presentacion_encabezado"] or manifiesto.get("fecha_presentacion"))
    base = {
        "accn": manifiesto["accn"], "cik": cik, "forma": forma,
        "fecha_presentacion": fecha_pres, "aceptacion_oficial": aceptacion,
        "conocido_desde": aceptacion, "conocido_desde_fuente": "encabezado",
        "periodo_reporte": _dia(_valor(raiz, "periodOfReport")),
        "fecha_presentacion_original": _dia(_valor(raiz, "dateOfOriginalSubmission")),
        "emisor_cik": int(emisor) if emisor is not None else None,
        "emisor_coincide": emisor is not None and int(emisor) == cik,
        "simbolo_reportado": _valor(raiz, "issuer/issuerTradingSymbol"),
        "propietario_cik": int(_num(_valor(dueno, "reportingOwnerId/rptOwnerCik")) or 0) or None if dueno is not None else None,
        "propietario_nombre": _valor(dueno, "reportingOwnerId/rptOwnerName") if dueno is not None else None,
        "otros_propietarios": "; ".join(o for o in otros if o) or None,
        "es_director": relacion("isDirector"), "es_directivo": relacion("isOfficer"),
        "es_10pct": relacion("isTenPercentOwner"), "es_otro": relacion("isOther"),
        "cargo": _valor(dueno, "reportingOwnerRelationship/officerTitle") if dueno is not None else None,
        "es_10b5_1": _bool(_valor(raiz, "aff10b5One")),
        **_prov(manifiesto),
    }
    filas = []
    for tabla, ruta in (("no_derivado", "nonDerivativeTable/nonDerivativeTransaction"),
                        ("derivado", "derivativeTable/derivativeTransaction")):
        for linea, t in enumerate(raiz.findall(ruta), start=1):
            filas.append({
                **base, "tabla": tabla, "linea": linea,
                "fecha_operacion": _dia(_valor(t, "transactionDate/value")),
                "clase_titulo": _valor(t, "securityTitle/value"),
                "codigo_operacion": _valor(t, "transactionCoding/transactionCode"),
                "acciones": _num(_valor(t, "transactionAmounts/transactionShares/value")),
                "precio": _num(_valor(t, "transactionAmounts/transactionPricePerShare/value")),
                "adquirido_dispuesto": _valor(t, "transactionAmounts/transactionAcquiredDisposedCode/value"),
                "acciones_despues": _num(_valor(t, "postTransactionAmounts/sharesOwnedFollowingTransaction/value")),
                "directo_indirecto": _valor(t, "ownershipNature/directOrIndirectOwnership/value"),
            })
    return enc, filas


# ------------------------------------------------------------------ filings
def _aplicar_pit(f: dict) -> None:
    if f.get("aceptacion_oficial"):
        f["conocido_desde"], f["conocido_desde_fuente"] = f["aceptacion_oficial"], "encabezado"
    elif f.get("fecha_presentacion"):
        f["conocido_desde"] = edgar.fin_de_dia_et(str(f["fecha_presentacion"]))
        f["conocido_desde_fuente"] = "fin_de_dia_presentacion"


def fusionar_filing(filings: dict[str, dict], fila: dict, prov: dict) -> None:
    """La fila más reciente de submissions actualiza; la hora oficial del encabezado y la primera ingesta se conservan."""
    previo = filings.get(fila["accn"])
    nuevo = {**(previo or {}), **{k: v for k, v in fila.items() if v is not None}, **prov}
    nuevo["fecha_presentacion"] = _dia(fila["fecha_presentacion"])
    nuevo["fecha_reporte"] = _dia(fila.get("fecha_reporte"))
    if previo is not None:
        nuevo["primera_ingesta"] = min(previo["primera_ingesta"], prov["ingested_at"])
    else:
        nuevo["primera_ingesta"] = prov["ingested_at"]
    _aplicar_pit(nuevo)
    filings[fila["accn"]] = nuevo


def aplicar_encabezado(filings: dict[str, dict], accn: str, cik: int, enc: dict, manifiesto: dict) -> None:
    """Un encabezado puede llegar sin fila de submissions (en una corrida parcial): la fila se crea con lo que trae."""
    prov = _prov(manifiesto)
    f = filings.get(accn)
    if f is None:
        f = {"accn": accn, "cik": cik, "forma": enc.get("forma_encabezado") or manifiesto.get("forma"),
             "fecha_presentacion": _dia(enc.get("fecha_presentacion_encabezado") or manifiesto.get("fecha_presentacion")),
             "primera_ingesta": prov["ingested_at"], **prov}
        filings[accn] = f
    f["aceptacion_oficial"] = enc["aceptacion_oficial"]
    if enc.get("nombre_en_filing"):
        f["nombre_en_filing"] = enc["nombre_en_filing"]
    _aplicar_pit(f)


# ------------------------------------------------------------------ XBRL
def filas_companyfacts(datos: dict, manifiesto: dict) -> list[dict]:
    cik, prov = int(manifiesto["cik"]), _prov(manifiesto)
    salida = []
    for taxonomia, conceptos in (datos.get("facts") or {}).items():
        for concepto, cuerpo in conceptos.items():
            for unidad, filas in (cuerpo.get("units") or {}).items():
                for r in filas:
                    salida.append({"cik": cik, "taxonomia": taxonomia, "concepto": concepto, "unidad": unidad,
                                   "inicio": _dia(r.get("start")), "fin": _dia(r.get("end")), "valor": _num(r.get("val")),
                                   "accn": r.get("accn"), "filed": _dia(r.get("filed")), "forma": r.get("form"),
                                   "fy": r.get("fy"), "fp": r.get("fp"), "frame": r.get("frame"),
                                   "primera_ingesta": prov["ingested_at"], **prov})
    return salida


def _llave_hecho(f: dict) -> tuple:
    return (f["taxonomia"], f["concepto"], f["unidad"], f["inicio"], f["fin"])


def consolidar_hechos(filas: list[dict], filings: dict[str, dict]) -> list[dict]:
    """Unión de fotos + orden de publicación de cada hecho + hora de `conocido_desde` por filing."""
    unicas: dict[tuple, dict] = {}
    for f in sorted(filas, key=lambda x: x["ingested_at"]):
        k = (*_llave_hecho(f), f["accn"], f["valor"])
        previo = unicas.get(k)
        if previo is not None:
            f = {**f, "primera_ingesta": min(previo["primera_ingesta"], f["primera_ingesta"])}
            if f.get("frame") is None:
                f["frame"] = previo.get("frame")
        unicas[k] = f
    por_hecho: dict[tuple, list[dict]] = defaultdict(list)
    for f in unicas.values():
        por_hecho[_llave_hecho(f)].append(f)
    salida = []
    lejano = dt.date(9999, 12, 31)
    for k in sorted(por_hecho, key=lambda t: tuple(str(x) for x in t)):
        grupo = sorted(por_hecho[k], key=lambda x: (x["filed"] or lejano, x["accn"] or "", x["valor"] is None, x["valor"] or 0))
        primera = grupo[0]
        orden, previo = 0, None
        for f in grupo:
            marca = (f["filed"], f["accn"])
            if marca != previo:
                orden, previo = orden + 1, marca
            filing = filings.get(f["accn"]) or {}
            cd, fuente = filing.get("conocido_desde"), filing.get("conocido_desde_fuente")
            if cd is None or fuente != "encabezado":
                # Sin encabezado: tope conservador con el `filed` del propio hecho.
                cd, fuente = (edgar.fin_de_dia_et(str(f["filed"])), "fin_de_dia_presentacion") if f["filed"] else (None, None)
            salida.append({**f, "orden_publicacion": orden, "es_primera_publicacion": orden == 1,
                           "valor_primera_publicacion": primera["valor"], "es_revision": f["valor"] != primera["valor"],
                           "conocido_desde": cd, "conocido_desde_fuente": fuente})
    return salida


# ------------------------------------------------------------------ calidad
def calidad_ticker(filings: list[dict], hechos: list[dict], form4: list[dict]) -> dict:
    con_hora = sum(1 for f in filings if f.get("conocido_desde_fuente") == "encabezado")
    return {
        "filings": len(filings), "filings_con_hora_oficial": con_hora,
        "hechos": len(hechos),
        "hechos_revisados": len({_llave_hecho(h) for h in hechos if h["es_revision"]}),
        "hechos_filed_antes_del_fin": sum(1 for h in hechos if h["filed"] and h["fin"] and h["filed"] < h["fin"]),
        "form4_operaciones": len(form4),
        "form4_presentado_antes_de_operar": sum(1 for f in form4 if f["fecha_presentacion"] and f["fecha_operacion"]
                                                and f["fecha_presentacion"] < f["fecha_operacion"]),
        "form4_emisor_distinto": sum(1 for f in form4 if not f["emisor_coincide"]),
    }


# ------------------------------------------------------------------ transformación
def _leer(almacen, llave: str | None) -> list[dict]:
    crudo = almacen.leer(llave) if llave else None
    return de_parquet(crudo) if crudo else []


def tickers_en_bronze(bronze_escritor: Escritor) -> list[str]:
    prefijo = bronze.prefijo_manifiestos(FUENTE, "submissions")
    return sorted({k[len(prefijo):].split("/", 1)[0] for k in bronze_escritor.listar(prefijo) if k.endswith(".ok.json")})


def _manifiestos(bronze_escritor: Escritor, dataset: str, desde: str | None) -> list[tuple[str, dict]]:
    salida = []
    for llave in bronze.listar_manifiestos_ok(bronze_escritor, FUENTE, dataset, desde):
        m = bronze.leer_manifiesto(bronze_escritor, llave)
        if m.get("archivo") and not m.get("error"):
            salida.append((llave, m))
    return salida


def transformar_ticker(bronze_escritor: Escritor, almacen, ticker: str, *, desde: str | None, reconstruir: bool) -> dict:
    """Una empresa. Regresa {manifiestos, errores, max_ingesta, calidad}."""
    errores: list[dict] = []
    manifiestos = 0
    max_ingesta = desde

    def procesar(dataset: str, funcion: Callable[[bytes, dict], None]) -> None:
        nonlocal manifiestos, max_ingesta
        for llave, man in _manifiestos(bronze_escritor, f"{dataset}/{ticker}", desde):
            try:
                funcion(bronze.leer_crudo(bronze_escritor, man, verificar=True), man)
            except Exception as e:
                errores.append({"manifiesto": llave, "error": f"{type(e).__name__}: {e}"[:300]})
                continue
            manifiestos += 1
            fi = _fecha_ingesta(llave)
            if fi and (max_ingesta is None or fi > max_ingesta):
                max_ingesta = fi

    previos = (lambda t: []) if reconstruir else (lambda t: _leer(almacen, llave_particion(t, ticker)))
    filings = {f["accn"]: f for f in previos("sec_filings")}
    filas_form4: list[dict] = []
    filas_facts: list[dict] = []

    def de_submissions(crudo: bytes, man: dict) -> None:
        datos = json.loads(crudo.decode("utf-8"))
        prov = _prov(man)
        for fila in edgar.filas_submissions(edgar.bloque_de_submissions(datos)):
            fusionar_filing(filings, {**fila, "cik": int(man["cik"])}, prov)

    def de_encabezado(crudo: bytes, man: dict) -> None:
        aplicar_encabezado(filings, man["accn"], int(man["cik"]), edgar.leer_encabezado(crudo, man["cik"]), man)

    def de_form4(crudo: bytes, man: dict) -> None:
        enc, filas = parsear_form4(crudo, man)
        aplicar_encabezado(filings, man["accn"], int(man["cik"]), enc, man)
        filas_form4.extend(filas)

    def de_facts(crudo: bytes, man: dict) -> None:
        filas_facts.extend(filas_companyfacts(json.loads(crudo.decode("utf-8")), man))

    procesar("submissions", de_submissions)
    procesar("encabezados", de_encabezado)
    procesar("form4", de_form4)
    procesar("companyfacts", de_facts)
    if not manifiestos:
        return {"manifiestos": 0, "errores": errores, "max_ingesta": max_ingesta, "calidad": None}

    lista_filings = [filings[a] for a in sorted(filings)]
    # Form 4: la llave es (accn, tabla, linea); un mismo documento vuelto a procesar da las mismas filas.
    form4 = {(f["accn"], f["tabla"], f["linea"]): f for f in [*previos("sec_form4"), *filas_form4]}
    lista_form4 = [form4[k] for k in sorted(form4)]
    hechos = consolidar_hechos([*previos("sec_hechos_xbrl"), *filas_facts], filings)
    almacen.escribir(llave_particion("sec_filings", ticker), a_parquet(lista_filings, ESQUEMA_FILINGS),
                     "application/vnd.apache.parquet")
    almacen.escribir(llave_particion("sec_form4", ticker), a_parquet(lista_form4, ESQUEMA_FORM4),
                     "application/vnd.apache.parquet")
    almacen.escribir(llave_particion("sec_hechos_xbrl", ticker), a_parquet(hechos, ESQUEMA_HECHOS),
                     "application/vnd.apache.parquet")
    return {"manifiestos": manifiestos, "errores": errores, "max_ingesta": max_ingesta,
            "calidad": calidad_ticker(lista_filings, hechos, lista_form4)}


def transformar_sec(bronze_escritor: Escritor, almacen, *, reloj: Callable[[], dt.datetime] | None = None,
                    reconstruir: bool = False, desde: str | None = None, tiempo_restante=None) -> dict:
    reloj = reloj or (lambda: dt.datetime.now(dt.timezone.utc))
    ahora = reloj()
    previo = almacen.leer(LLAVE_ESTADO)
    estado = json.loads(previo.decode("utf-8")) if previo else {}
    por_ticker: dict = estado.get("tickers", {})
    # Una reconstrucción puede tardar varias invocaciones: lo ya rehecho se anota para no empezar de cero.
    rehechos = set(estado.get("reconstruccion", [])) if reconstruir else set()
    tickers = tickers_en_bronze(bronze_escritor)
    errores: list[dict] = []
    calidad: dict[str, dict] = {}
    manifiestos = 0
    pendientes: list[str] = []
    for i, ticker in enumerate(tickers):
        if ticker in rehechos:
            continue
        if tiempo_restante is not None and tiempo_restante() < MARGEN_TIEMPO_S:
            pendientes = [t for t in tickers[i:] if t not in rehechos]
            break
        d = None if reconstruir else (desde or por_ticker.get(ticker))
        r = transformar_ticker(bronze_escritor, almacen, ticker, desde=d, reconstruir=reconstruir)
        manifiestos += r["manifiestos"]
        errores += [{"ticker": ticker, **e} for e in r["errores"]]
        if r["calidad"]:
            calidad[ticker] = r["calidad"]
        if r["max_ingesta"]:
            por_ticker[ticker] = r["max_ingesta"]
        if reconstruir:
            rehechos.add(ticker)
        # El avance se guarda por ticker: si la Lambda se corta, lo hecho no se repite.
        nuevo = {"tickers": por_ticker, "actualizado": reloj().isoformat(timespec="seconds")}
        if reconstruir:
            nuevo["reconstruccion"] = sorted(rehechos)
        almacen.escribir(LLAVE_ESTADO, json.dumps(nuevo).encode("utf-8"), "application/json")
    if reconstruir and not pendientes:
        almacen.escribir(LLAVE_ESTADO, json.dumps({"tickers": por_ticker, "actualizado": reloj().isoformat(timespec="seconds")})
                         .encode("utf-8"), "application/json")
    resumen = {
        "ejecutado": ahora.isoformat(timespec="seconds"),
        "tablas": sorted(TABLAS),
        "reconstruir": reconstruir,
        "manifiestos_procesados": manifiestos,
        "errores": errores,
        "pendientes": pendientes,
        "calidad": calidad,
        "form4_presentado_antes_de_operar": sum(c["form4_presentado_antes_de_operar"] for c in calidad.values()),
    }
    if manifiestos or errores:
        almacen.escribir(f"silver/_calidad/fecha={ahora:%Y-%m-%d}/{ahora:%H%M%S}Z_sec.json",
                         json.dumps(resumen, ensure_ascii=False, default=str, indent=1).encode("utf-8"), "application/json")
    log.info("sec %s", json.dumps({k: resumen[k] for k in ("manifiestos_procesados", "pendientes")}))
    return resumen
