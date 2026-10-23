"""Arma los CSV de F01 en data/f01/ desde los 6-K de TSMC en SEC EDGAR (enmienda 1, D-026). Sin precios.

Uso:
    $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe -m eslabon.experimentos.f01.construir

Pasos: (1) lista los 6-K 2015-10..2026-10 (submissions de data.sec.gov); (2) clasifica cada uno (mensual / guía /
otro) bajando lo mínimo, con caché en data/f01/crudo/edgar/; (3) t0 = primera sesión NYSE cuya apertura es posterior
a la aceptación en EDGAR (encabezado, hora del Este); (4) escribe filings_6k.csv, comunicados_mensuales.csv,
guias_trimestrales.csv, verificacion_serie.json, eventos.csv y resumen.json. Si la SEC bloquea, se detiene.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from collections import Counter
from pathlib import Path

from eslabon.experimentos.f01 import eventos, t0, verificacion
from eslabon.experimentos.f01.catalogo import Clasificado, clasificar
from eslabon.experimentos.f01.descarga import Bloqueado
from eslabon.experimentos.f01.edgar import ClienteEdgar, cargar_config, listar_6k

RAIZ = Path(__file__).resolve().parents[4]
DATA = RAIZ / "data" / "f01"
CSV_PROPIO = RAIZ / "data" / "archivo" / "taiwan" / "ir" / "ingresos_mensuales_15.csv"
CONFIG_SEC = RAIZ / "config" / "sec.json"


def periodos(inicio: str = "2016-01", fin: str = "2026-09") -> list[str]:
    a, m = int(inicio[:4]), int(inicio[5:])
    out = []
    while f"{a:04d}-{m:02d}" <= fin:
        out.append(f"{a:04d}-{m:02d}")
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return out


def trimestres(inicio: str = "2015Q4", fin: str = "2026Q4") -> list[str]:
    a, q = int(inicio[:4]), int(inicio[-1])
    out = []
    while (a, q) <= (int(fin[:4]), int(fin[-1])):
        out.append(f"{a}Q{q}")
        a, q = (a + 1, 1) if q == 4 else (a, q + 1)
    return out


def trimestre_inferido(aceptacion: dt.datetime) -> str:
    """TSMC reporta el trimestre anterior en el primer mes del trimestre siguiente y guía ese trimestre."""
    return f"{aceptacion.year}Q{(aceptacion.month - 1) // 3 + 1}"


def _json_como_et(acceptance_json: str) -> dt.datetime:
    """Referencia: lee el campo del JSON como si fuera hora del Este (lectura literal descartada; ver edgar.py)."""
    return dt.datetime.strptime(acceptance_json[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=t0.TZ_NY)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default=str(DATA))
    a = ap.parse_args(argv)
    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)
    cfg = cargar_config(CONFIG_SEC)
    cliente = ClienteEdgar(salida / "crudo" / "edgar", cfg["user_agent"], cfg.get("peticiones_por_segundo", 2))

    try:
        filings = listar_6k(cliente)
        clasificados: list[Clasificado] = [clasificar(cliente, f) for f in filings]
    except Bloqueado as e:
        (salida / "estado_descarga.json").write_text(json.dumps(
            {"resultado": "bloqueado_sec", "detalle": str(e),
             "consultado_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")},
            ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"SEC bloqueó: {e}")
        return 2
    (salida / "estado_descarga.json").write_text(json.dumps(
        {"resultado": "ok_edgar", "filings_6k": len(filings), "peticiones_nuevas": cliente.peticiones,
         "consultado_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")},
        ensure_ascii=False, indent=2), encoding="utf-8")

    _csv(salida / "filings_6k.csv", [{
        "accession": k.filing.accession, "form": k.filing.form, "filing_date": k.filing.filing_date,
        "aceptacion_edgar_et": k.aceptacion_et.isoformat() if k.aceptacion_et else "",
        "acceptance_json_ref": k.filing.acceptance_json, "tipo": k.tipo, "motivo": k.motivo,
        "periodo_mensual": k.mensual.periodo if k.mensual else "",
        "trimestre_guia": (k.guia.trimestre or "") if k.guia else "",
        "documentos": "|".join(k.documentos), "errores": " | ".join(k.errores)} for k in clasificados])

    from eslabon.silver.calendario import CalendarioXNYS
    cal = CalendarioXNYS("2015-01-01")

    # --- mensuales: primera aceptación por periodo (point-in-time) ---
    por_periodo: dict[str, list[Clasificado]] = {}
    for k in clasificados:
        if k.mensual:
            por_periodo.setdefault(k.mensual.periodo, []).append(k)
    filas_com, para_eventos = [], {}
    for p in periodos():
        ks = sorted(por_periodo.get(p, []), key=lambda k: k.aceptacion_et)
        if not ks:
            filas_com.append({"periodo": p, "ingreso_ntd_millones": None, "ingreso_texto_millones": None,
                              "fuente_cifra": "", "fecha_publicacion": None, "hora_publicacion": "",
                              "aceptacion_edgar_et": "", "acceptance_json_ref": "", "accession": "",
                              "fuente_url": "", "fecha_hora_fuente_tipo": "no_encontrada", "t0": None,
                              "t0_si_json_como_et": None, "otros_6k_mismo_periodo": "",
                              "nota": "sin 6-K mensual en EDGAR"})
            para_eventos[p] = {"ingreso_ntd_millones": None, "t0": None, "motivo_sin_t0": "sin_6k_mensual"}
            continue
        k = ks[0]
        t0_d = t0.t0_desde_publicacion(k.aceptacion_et, cal)
        t0_alt = t0.t0_desde_publicacion(_json_como_et(k.filing.acceptance_json), cal)
        filas_com.append({
            "periodo": p, "ingreso_ntd_millones": k.mensual.ingreso_ntd_millones,
            "ingreso_texto_millones": k.mensual.ingreso_texto_millones, "fuente_cifra": k.mensual.fuente_cifra,
            "fecha_publicacion": k.mensual.fecha_publicacion, "hora_publicacion": "",
            "aceptacion_edgar_et": k.aceptacion_et.isoformat(), "acceptance_json_ref": k.filing.acceptance_json,
            "accession": k.filing.accession, "fuente_url": k.url_mensual, "fecha_hora_fuente_tipo": "exacta",
            "t0": t0_d, "t0_si_json_como_et": t0_alt,
            "otros_6k_mismo_periodo": "|".join(x.filing.accession for x in ks[1:]),
            "nota": "hora = aceptacion EDGAR (encabezado, ET); fecha_publicacion = fecha del comunicado (Taiwan)"})
        para_eventos[p] = {"ingreso_ntd_millones": k.mensual.ingreso_ntd_millones, "t0": t0_d, "motivo_sin_t0": ""}
    _csv(salida / "comunicados_mensuales.csv", filas_com)

    # --- guías: primera aceptación por trimestre guiado ---
    por_trim: dict[str, list[Clasificado]] = {}
    avisos_trim = []
    for k in clasificados:
        if k.guia:
            inferido = trimestre_inferido(k.aceptacion_et)
            q = k.guia.trimestre or inferido
            if k.guia.trimestre and k.guia.trimestre != inferido:
                avisos_trim.append(f"{k.filing.accession}: texto dice {k.guia.trimestre}, fecha sugiere {inferido}")
            por_trim.setdefault(q, []).append(k)
    guias, filas_guia = [], []
    for q in trimestres():
        ks = sorted(por_trim.get(q, []), key=lambda k: k.aceptacion_et)
        if not ks:
            filas_guia.append({"trimestre_guiado": q, "aceptacion_edgar_et": "", "fecha_comunicado": "",
                               "ingreso_min": "", "ingreso_max": "", "moneda_guia": "", "tipo_cambio_supuesto": "",
                               "guia_ntd_millones": "", "punto_medio_ntd_si_guia_en_ntd": "", "trimestre_de": "",
                               "accession": "", "fuente_url": "", "nota": "sin 6-K con guía en EDGAR"})
            continue
        k = ks[0]
        g = eventos.GuiaTrimestral(q, k.aceptacion_et, k.guia.ingreso_min, k.guia.ingreso_max, k.guia.moneda,
                                   k.guia.tipo_cambio)
        guias.append(g)
        gn = eventos.guia_ntd_millones(g)
        filas_guia.append({
            "trimestre_guiado": q, "aceptacion_edgar_et": k.aceptacion_et.isoformat(),
            "fecha_comunicado": k.aceptacion_et.date(), "ingreso_min": k.guia.ingreso_min,
            "ingreso_max": k.guia.ingreso_max, "moneda_guia": k.guia.moneda,
            "tipo_cambio_supuesto": k.guia.tipo_cambio, "guia_ntd_millones": round(gn, 3) if gn else "",
            "punto_medio_ntd_si_guia_en_ntd": ((k.guia.ingreso_min + k.guia.ingreso_max) / 2 * 1000
                                               if k.guia.moneda == "TWD" else ""),
            "trimestre_de": "texto" if k.guia.trimestre else "inferido_por_fecha",
            "accession": k.filing.accession, "fuente_url": k.url_guia,
            "nota": "" if k.guia.moneda == "USD" else "guia en NT$: el pre-registro no la cubre (decision pendiente)"})
    _csv(salida / "guias_trimestrales.csv", filas_guia)

    hist = verificacion.serie_historica_tsmc(CSV_PROPIO) if CSV_PROPIO.exists() else {}
    ver = verificacion.comparar(hist, {f["periodo"]: f["ingreso_ntd_millones"] for f in filas_com})
    ver["cobertura"] = f"{ver['n_comparados']}/{len(filas_com)}"
    ver["detalle_mayores"] = verificacion.mayores_diferencias(
        hist, {f["periodo"]: f["ingreso_ntd_millones"] for f in filas_com}, 5)
    (salida / "verificacion_serie.json").write_text(json.dumps(ver, ensure_ascii=False, indent=2), encoding="utf-8")

    evs = eventos.construir_eventos(para_eventos, guias)
    _csv(salida / "eventos.csv", evs)
    motivos = Counter(e["motivo_exclusion"] for e in evs if e["excluido"])
    resumen = {
        "eventos": len(evs), "validos": sum(1 for e in evs if not e["excluido"]),
        "excluidos_por_motivo": dict(motivos),
        "validos_entrenamiento": sum(1 for e in evs if not e["excluido"] and e["periodo"] <= "2021-12"),
        "validos_validacion": sum(1 for e in evs if not e["excluido"] and e["periodo"] >= "2022-01"),
        "t0_distinto_si_json_como_et": sum(1 for f in filas_com if f["t0"] and f["t0"] != f["t0_si_json_como_et"]),
        "clasificacion_6k": dict(Counter(k.tipo for k in clasificados)),
        "avisos_trimestre": avisos_trim,
        "errores_parseo": [e for k in clasificados for e in k.errores],
        "entrenamiento_S": eventos.resumen_entrenamiento(evs),
    }
    (salida / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2, default=str),
                                         encoding="utf-8")
    print(json.dumps({k: resumen[k] for k in ("eventos", "validos", "excluidos_por_motivo")}, ensure_ascii=False))
    print(f"verificacion: {ver['decision']} n={ver['n_comparados']} dif_max={ver['dif_max']}")
    return 0


def _csv(ruta: Path, filas: list[dict]) -> None:
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        for r in filas:
            w.writerow({k: ("" if v is None else v) for k, v in r.items()})


if __name__ == "__main__":
    raise SystemExit(main())
