"""Correcciones manuales de precios: validación, aplicación en silver y rendimientos que las respetan."""

from __future__ import annotations

import copy
import datetime as dt
import io
import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from conftest import RelojFalso
from test_silver import cargar_bronze

from eslabon.silver import correcciones as corr
from eslabon.silver import handler as hs
from eslabon.silver.almacen import AlmacenLocal
from eslabon.silver.calendario import CalendarioXNYS
from eslabon.silver.transformar import ESQUEMA_ACCIONES, llave_particion, transformar

RAIZ = Path(__file__).resolve().parents[2]
D = dt.date


@pytest.fixture(scope="module")
def calendario():
    return CalendarioXNYS(inicio="2015-01-01")


def base(**cambios) -> dict:
    c = {"id": "C-900", "ticker": "SPY", "fecha": "2025-07-03", "tipo": "split_faltante", "factor_split": 2.0,
         "fuente_afectada": "tiingo", "motivo": "prueba", "autor": "pruebas", "registrado": "2026-10-23",
         "estado": "propuesta", "evidencia": [{"url": "https://www.sec.gov/x", "fecha": "2025-07-01", "que": "8-K"}]}
    c.update(cambios)
    return c


def test_el_archivo_versionado_es_valido_y_trae_evidencia():
    crudo = (RAIZ / "config" / "correcciones_precios.json").read_bytes()
    cs = corr.cargar(crudo)
    assert {c["id"] for c in cs} >= {"C-001", "C-002", "C-003"}
    por_id = {c["id"]: c for c in cs}
    assert por_id["C-001"]["ticker"] == "GOOGL" and por_id["C-001"]["factor_split"] == 2.0
    assert por_id["C-002"]["tipo"] == "cierre_erroneo" and por_id["C-002"]["ticker"] == "XSD"
    for c in cs:
        assert all(e["url"].startswith(("https://", "s3://", "athena:", "repo:")) for e in c["evidencia"])
    assert ("tiingo", "GOOGL", D(2014, 4, 3)) in corr.dividendos_reclasificados(cs)


@pytest.mark.parametrize("cambio, mensaje", [
    ({"evidencia": []}, "falta 'evidencia'"),
    ({"evidencia": [{"url": "https://x"}]}, "'url' y 'fecha'"),
    ({"tipo": "precio_nuevo"}, "tipo desconocido"),
    ({"factor_split": 1}, "distinto de 1"),
    ({"fecha": "03/07/2025"}, "no es fecha"),
    ({"tipo": "cierre_erroneo", "cierre_sustituto": 10.0}, "nunca se inventa"),
])
def test_validacion_rechaza_correcciones_mal_capturadas(cambio, mensaje):
    with pytest.raises(corr.CorreccionInvalida, match=mensaje):
        corr.cargar({"correcciones": [base(**cambio)]})


@pytest.mark.parametrize("cambio, mensaje", [
    ({}, "'campo' = 'maximo' o 'minimo'"),
    ({"campo": "cierre"}, "'campo' = 'maximo' o 'minimo'"),
    ({"campo": "maximo", "maximo": 123.1}, "nunca se inventa"),
    ({"campo": "maximo", "maximo_sustituto": 123.1}, "nunca se inventa"),
])
def test_validacion_extremo_erroneo(cambio, mensaje):
    with pytest.raises(corr.CorreccionInvalida, match=mensaje):
        corr.cargar({"correcciones": [base(tipo="extremo_erroneo", factor_split=None, **cambio)]})
    with pytest.raises(corr.CorreccionInvalida, match="solo aplica a extremo_erroneo"):
        corr.cargar({"correcciones": [base(tipo="cierre_erroneo", campo="maximo")]})


def test_extremo_erroneo_c007_nvda_y_no_se_salta_en_rendimientos():
    cs = corr.cargar((RAIZ / "config" / "correcciones_precios.json").read_bytes())
    c7 = {c["id"]: c for c in cs}["C-007"]
    assert (c7["ticker"], c7["fecha"], c7["tipo"], c7["campo"], c7["fuente_afectada"], c7["estado"]) == \
        ("NVDA", "2024-06-10", "extremo_erroneo", "maximo", "alpaca", "aprobada")
    assert corr.extremos_erroneos(cs, "alpaca", solo_aprobadas=True) == [
        {"id": "C-007", "fuente": "alpaca", "ticker": "NVDA", "fecha": D(2024, 6, 10), "campo": "maximo"}]
    assert corr.extremos_erroneos(cs, "tiingo") == []
    # El cierre es bueno: no entra en las barras que se saltan para rendimientos.
    assert ("NVDA", D(2024, 6, 10)) not in corr.barras_dudosas(cs)
    # Pero sí queda registrada en barras_dudosas con tipo y campo.
    filas = corr.filas_dudosas(cs)[("alpaca", 2024)]
    assert [(f["ticker"], f["id_correccion"], f["tipo"], f["campo"]) for f in filas] == \
        [("NVDA", "C-007", "extremo_erroneo", "maximo")]
    assert all(f["tipo"] == "cierre_erroneo" and f["campo"] is None
               for (fu, _), v in corr.filas_dudosas(cs).items() if fu == "tiingo" for f in v)


def test_ids_repetidos_y_retiradas():
    with pytest.raises(corr.CorreccionInvalida, match="repetido"):
        corr.cargar({"correcciones": [base(), base()]})
    assert corr.cargar({"correcciones": [base(estado="retirada")]}) == []


def test_rendimientos_con_split_manual_y_barra_dudosa():
    # GOOGL 2014: el crudo cae a la mitad el día ex; con el split manual el rendimiento es +0.70 %.
    googl = [(D(2014, 4, 1), 1134.89), (D(2014, 4, 2), 1135.10), (D(2014, 4, 3), 571.50)]
    sin = corr.rendimientos_corregidos(googl)
    assert sin[-1]["rendimiento"] == pytest.approx(571.5 / 1135.1 - 1)
    con = corr.rendimientos_corregidos(googl, splits={D(2014, 4, 3): 2.0})
    assert con[-1]["rendimiento"] == pytest.approx(0.00696, abs=1e-5) and con[-1]["factor"] == 2.0
    # XSD 2010: la barra dudosa se salta y el 05-07 se mide contra el 05-05 (dos sesiones).
    xsd = [(D(2010, 5, 5), 47.59), (D(2010, 5, 6), 22.97), (D(2010, 5, 7), 45.39)]
    r = corr.rendimientos_corregidos(xsd, dudosas={D(2010, 5, 6)})
    assert len(r) == 1 and r[0]["fecha_previa"] == D(2010, 5, 5)
    assert r[0]["rendimiento"] == pytest.approx(45.39 / 47.59 - 1)
    # Un split dentro del hueco que deja la barra dudosa también se aplica.
    r = corr.rendimientos_corregidos(xsd, splits={D(2010, 5, 6): 2.0}, dudosas={D(2010, 5, 6)})
    assert r[0]["factor"] == 2.0


def test_silver_escribe_split_manual_y_barras_dudosas(bronze, tmp_path, calendario):
    reloj = RelojFalso(dt.datetime(2025, 7, 9, 1, 0, tzinfo=dt.timezone.utc))
    cargar_bronze(bronze, reloj)
    almacen = AlmacenLocal(tmp_path / "silver")
    cs = corr.cargar({"correcciones": [
        base(),
        base(id="C-901", ticker="NVDA", fecha="2025-07-02", tipo="cierre_erroneo", factor_split=None),
        base(id="C-903", ticker="NVDA", fecha="2025-07-03", tipo="extremo_erroneo", campo="maximo",
             fuente_afectada="alpaca", factor_split=None),
    ]})
    r = transformar(bronze, almacen, calendario, reloj=reloj, correcciones=cs)
    rc = r["correcciones"]
    assert rc["cargadas"] and rc["splits_manuales"] == 1 and rc["barras_dudosas"] == 2
    tx = pq.read_table(io.BytesIO(almacen.leer(llave_particion("barras_dudosas", "alpaca", 2025))))
    assert tx.schema.equals(corr.ESQUEMA_DUDOSAS)
    assert [(f["ticker"], f["fecha"], f["tipo"], f["campo"]) for f in tx.to_pylist()] == \
        [("NVDA", D(2025, 7, 3), "extremo_erroneo", "maximo")]
    assert rc["dudosas_sin_barra"] == [] and rc["splits_en_dia_sin_sesion"] == []
    ta = pq.read_table(io.BytesIO(almacen.leer(llave_particion("acciones_corporativas", "manual", 2025))))
    assert ta.schema.equals(ESQUEMA_ACCIONES)
    fila = ta.to_pylist()[0]
    assert (fila["ticker"], fila["fecha_ex"], fila["tipo"], fila["factor_split"]) == ("SPY", D(2025, 7, 3), "split", 2.0)
    assert fila["id_fuente"] == "C-900" and fila["archivo_origen"] == "config/correcciones_precios.json#C-900"
    assert json.loads(fila["detalle"])["evidencia"][0]["url"] == "https://www.sec.gov/x"
    td = pq.read_table(io.BytesIO(almacen.leer(llave_particion("barras_dudosas", "tiingo", 2025)))).to_pylist()
    assert [(f["ticker"], f["fecha"], f["id_correccion"]) for f in td] == [("NVDA", D(2025, 7, 2), "C-901")]
    # El precio NO se toca: la barra sigue en barras_diarias con su cierre original.
    tb = pq.read_table(io.BytesIO(almacen.leer(llave_particion("barras_diarias", "tiingo", 2025)))).to_pandas()
    assert tb[(tb.ticker == "NVDA") & (tb.fecha == D(2025, 7, 2))]["cierre"].item() == 150.0
    # Retirar la corrección deja la partición vacía (no se borra nada, pero ya no aplica).
    retirada = copy.deepcopy(cs)
    retirada[1]["estado"] = "retirada"
    transformar(bronze, almacen, calendario, reloj=reloj, correcciones=corr.cargar({"correcciones": retirada}))
    assert pq.read_table(io.BytesIO(almacen.leer(llave_particion("barras_dudosas", "tiingo", 2025)))).num_rows == 0


def test_barra_dudosa_inexistente_hace_sonar_la_alarma(bronze, tmp_path, calendario):
    reloj = RelojFalso(dt.datetime(2025, 7, 9, 1, 0, tzinfo=dt.timezone.utc))
    cargar_bronze(bronze, reloj)
    almacen = AlmacenLocal(tmp_path / "silver")
    mala = base(id="C-902", ticker="NVDA", fecha="2025-07-04", tipo="cierre_erroneo", factor_split=None)  # feriado
    almacen.escribir(corr.LLAVE_CONFIG, json.dumps({"correcciones": [mala]}).encode("utf-8"))
    with pytest.raises(hs.FallaSilver, match="barra dudosa inexistente"):
        hs.ejecutar({"tablas": ["precios"]}, None, bronze=bronze, almacen=almacen, calendario=calendario, reloj=reloj)


def test_sin_archivo_de_correcciones_no_se_toca_nada(bronze, tmp_path, calendario):
    reloj = RelojFalso(dt.datetime(2025, 7, 9, 1, 0, tzinfo=dt.timezone.utc))
    cargar_bronze(bronze, reloj)
    almacen = AlmacenLocal(tmp_path / "silver")
    r = hs.ejecutar({"tablas": ["precios"]}, None, bronze=bronze, almacen=almacen, calendario=calendario, reloj=reloj)
    assert r["correcciones"] == {"cargadas": False, "splits_manuales": None, "barras_dudosas": None}
    assert not almacen.listar("silver/barras_dudosas/")
