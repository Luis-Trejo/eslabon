"""Arma los CSV de F01 en data/f01/ (sin precios).

Uso:
    .venv\\Scripts\\python.exe -I -m eslabon.experimentos.f01.construir [--sin-red]
        [--regla-solo-fecha conservadora|hora_tipica] [--hora-tipica HH:MM]

Pasos: (1) intenta bajar el archivo de comunicados de pr.tsmc.com (robots.txt primero; si hay bloqueo se detiene y
lo registra en estado_descarga.json, sin insistir ni usar otra vía); (2) parsea lo que haya en caché
(data/f01/crudo/); (3) agrega los datos verificados a mano con fuente; (4) escribe comunicados_mensuales.csv,
guias_trimestrales.csv, verificacion_serie.json y eventos.csv.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
from pathlib import Path

from eslabon.experimentos.f01 import descarga, eventos, parseo, t0, verificacion

RAIZ = Path(__file__).resolve().parents[4]
DATA = RAIZ / "data" / "f01"
CSV_PROPIO = RAIZ / "data" / "archivo" / "taiwan" / "ir" / "ingresos_mensuales_15.csv"
URL_ARCHIVO_PR = "https://pr.tsmc.com/english/news-archives"

# Datos verificados por un agente con fuente y fecha (no bajados por este script). Cada uno lleva su procedencia.
VERIFICADOS = {
    "2026-09": {"ingreso_ntd_millones": 511860.0, "fecha_publicacion": dt.date(2026, 10, 8), "hora": None,
                "fuente_url": "https://pr.tsmc.com/english/news/3343",
                "nota": "verificado por el esceptico 2026-10-23 (hipotesis/candidatas/2026-10-23/esceptico.json)"},
}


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


def enlaces_comunicados(html: str, base: str = "https://pr.tsmc.com") -> list[tuple[str, str]]:
    """(titulo, url) de los enlaces 'TSMC Reports ... Revenue ...' de una página de archivo. NO validado con la
    página real (bloqueada al construirlo)."""
    from bs4 import BeautifulSoup

    s = BeautifulSoup(html, "lxml")
    out = []
    for a in s.find_all("a", href=True):
        titulo = a.get_text(" ", strip=True)
        if re.search(r"Revenue (?:for|Report)", titulo, re.IGNORECASE) and "TSMC" in titulo:
            href = a["href"] if a["href"].startswith("http") else base + a["href"]
            out.append((titulo, href))
    return out


def intentar_descarga(d: descarga.Descargador) -> dict:
    estado = {"consultado_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
              "url": URL_ARCHIVO_PR, "resultado": None, "detalle": None, "comunicados_en_cache": 0}
    try:
        html = d.bajar(URL_ARCHIVO_PR).decode("utf-8", "replace")
        enlaces = enlaces_comunicados(html)
        for _titulo, url in enlaces:
            d.bajar(url)
        estado.update(resultado="ok", comunicados_en_cache=len(enlaces))
    except descarga.Bloqueado as e:
        estado.update(resultado="bloqueado", detalle=str(e))
    return estado


def leer_cache(carpeta: Path) -> dict[str, parseo.ComunicadoMensual]:
    from bs4 import BeautifulSoup

    out = {}
    for f in sorted(carpeta.glob("pr.tsmc.com_english_news_*")):
        texto = BeautifulSoup(f.read_bytes(), "lxml").get_text(" ", strip=True)
        try:
            c = parseo.parse_mensual(texto)
        except ValueError:
            continue
        out[c.periodo] = c
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-red", action="store_true", help="no intenta bajar nada; usa solo la caché")
    ap.add_argument("--regla-solo-fecha", default="conservadora", choices=["conservadora", "hora_tipica"])
    ap.add_argument("--hora-tipica", default=None, help="HH:MM hora de Taiwán (solo con evidencia)")
    ap.add_argument("--salida", default=str(DATA))
    a = ap.parse_args(argv)
    salida = Path(a.salida)
    crudo = salida / "crudo"
    salida.mkdir(parents=True, exist_ok=True)

    ruta_estado = salida / "estado_descarga.json"
    if a.sin_red:  # conserva el estado de la última descarga real (p. ej. el bloqueo)
        estado = json.loads(ruta_estado.read_text(encoding="utf-8")) if ruta_estado.exists() else \
            {"resultado": "sin_red", "detalle": "corrida con --sin-red y sin descarga previa"}
    else:
        estado = intentar_descarga(descarga.Descargador(crudo))
        ruta_estado.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")

    from eslabon.silver.calendario import CalendarioXNYS
    cal = CalendarioXNYS("2015-01-01")
    hora_tipica = dt.time.fromisoformat(a.hora_tipica) if a.hora_tipica else None

    cache = leer_cache(crudo)
    filas_com, para_eventos = [], {}
    for p in periodos():
        c = cache.get(p)
        v = VERIFICADOS.get(p)
        ingreso = fecha = hora = None
        fuente, tipo, nota = "", "no_encontrada", ""
        if c:
            ingreso, fecha, hora, fuente = c.ingreso_ntd_millones, c.fecha_publicacion, c.hora_publicacion, "cache"
        elif v:
            ingreso, fecha, hora, fuente, nota = (v["ingreso_ntd_millones"], v["fecha_publicacion"], v["hora"],
                                                  v["fuente_url"], v["nota"])
        t0_d, motivo = None, ""
        if fecha and hora:
            tipo = "exacta"
            t0_d = t0.t0_desde_publicacion(dt.datetime.combine(fecha, hora, tzinfo=t0.TZ_TAIWAN), cal)
        elif fecha:
            tipo = "solo_fecha"
            t0_d = t0.t0_solo_fecha(fecha, cal, a.regla_solo_fecha, hora_tipica)
            nota = (nota + f"; t0 con regla {a.regla_solo_fecha}").strip("; ")
        else:
            motivo = "comunicado_no_disponible (pr.tsmc.com bloqueado)" if estado.get("resultado") == "bloqueado" \
                else "comunicado_no_disponible"
        filas_com.append({"periodo": p, "ingreso_ntd_millones": ingreso, "fecha_publicacion": fecha,
                          "hora_publicacion": f"{hora.isoformat()}+08:00" if hora else "", "fuente_url": fuente,
                          "fecha_hora_fuente_tipo": tipo, "t0": t0_d, "nota": nota or motivo})
        para_eventos[p] = {"ingreso_ntd_millones": ingreso, "t0": t0_d, "motivo_sin_t0": motivo}

    _csv(salida / "comunicados_mensuales.csv", filas_com)

    guias: list[eventos.GuiaTrimestral] = []  # sin fuente accesible (investor.tsmc.com bloqueado)
    _csv(salida / "guias_trimestrales.csv", [
        {"trimestre_guiado": q, "fecha_publicacion_guia": "", "ingreso_min": "", "ingreso_max": "",
         "moneda_guia": "", "tipo_cambio_supuesto": "", "fuente_url": "",
         "nota": "no_encontrada: investor.tsmc.com y pr.tsmc.com responden 403 (Cloudflare) a este cliente"}
        for q in trimestres()])

    hist = verificacion.serie_historica_tsmc(CSV_PROPIO) if CSV_PROPIO.exists() else {}
    ver = verificacion.comparar(hist, {p: f["ingreso_ntd_millones"] for p, f in zip(periodos(), filas_com)})
    ver["cobertura"] = f"{ver['n_comparados']}/{len(filas_com)}"
    if ver["n_comparados"] < len(filas_com):
        ver["decision"] = f"PARCIAL ({ver['cobertura']} meses): {ver['decision']}; no basta para aceptar la serie"
    (salida / "verificacion_serie.json").write_text(json.dumps(ver, ensure_ascii=False, indent=2), encoding="utf-8")

    evs = eventos.construir_eventos(para_eventos, guias)
    _csv(salida / "eventos.csv", evs)
    n_ok = sum(1 for e in evs if not e["excluido"])
    print(f"descarga: {estado.get('resultado')} | comunicados con fecha: "
          f"{sum(1 for f in filas_com if f['t0'])}/{len(filas_com)} | eventos validos: {n_ok}/{len(evs)} | "
          f"verificacion: {ver['decision']} (n={ver['n_comparados']}, dif_max={ver['dif_max']})")
    return 0


def _csv(ruta: Path, filas: list[dict]) -> None:
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        for r in filas:
            w.writerow({k: ("" if v is None else v) for k, v in r.items()})


if __name__ == "__main__":
    raise SystemExit(main())
