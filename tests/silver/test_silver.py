"""Bronze -> silver: tipos, calendario XNYS, split/dividendo, deduplicación, crudo intacto e idempotencia."""

from __future__ import annotations

import datetime as dt
import io

import pandas as pd
import pyarrow.parquet as pq
import pytest
from conftest import ClienteFalso, RelojFalso, ServidorAlpaca, ServidorTiingo, barra_alpaca, fila_tiingo, sin_dormir

from eslabon.conectores.alpaca import handler as ha
from eslabon.conectores.comun import universo as uni
from eslabon.conectores.tiingo import handler as ht
from eslabon.datos import FuenteAlpaca, FuenteTiingo, Panel
from eslabon.silver import handler as hs
from eslabon.silver.almacen import AlmacenLocal
from eslabon.silver.calendario import CalendarioXNYS
from eslabon.silver.transformar import ESQUEMA_ACCIONES, ESQUEMA_BARRAS, llave_particion, transformar

U = uni.Universo("t1", "2025-06-01", ("SPY", "NVDA"), ())
ENTORNO = {"ESLABON_UNIVERSO": uni.compacto(U), "ESLABON_ALPACA_KEY_ID": "i", "ESLABON_ALPACA_SECRET": "s",
           "ESLABON_TIINGO_TOKEN": "t"}
SESIONES = ["2025-07-01", "2025-07-02", "2025-07-03", "2025-07-07", "2025-07-08"]


@pytest.fixture(scope="module")
def calendario():
    return CalendarioXNYS(inicio="2015-01-01")


def cargar_bronze(bronze, reloj, cierre_nvda=150.0, alpaca_extra=None):
    barras = {
        "SPY": [barra_alpaca(d, 600.0 + i, hora_utc="04:00:00") for i, d in enumerate(SESIONES)]
        + [barra_alpaca("2025-07-04", 999.0, hora_utc="04:00:00")],  # feriado: no hubo sesión
        "NVDA": [barra_alpaca(d, cierre_nvda if d < "2025-07-07" else cierre_nvda / 10, hora_utc="04:00:00")
                 for d in SESIONES],
    }
    for s, extra in (alpaca_extra or {}).items():
        barras[s] += extra
    acciones = {"forward_splits": [{"id": "s1", "symbol": "NVDA", "new_rate": 10, "old_rate": 1, "ex_date": "2025-07-07"}],
                "cash_dividends": [{"id": "d1", "symbol": "SPY", "rate": 1.7, "ex_date": "2025-07-02"},
                                   {"id": "d2", "symbol": "SPY", "rate": 0.3, "ex_date": "2025-07-02"}]}
    evento = {"modo": "historico", "desde": "2025-07-01", "hasta": "2025-07-08", "datasets": ["barras_1d", "acciones_corporativas"],
              "trabajo": f"h-{reloj.t:%H%M%S}"}
    ha.ejecutar(evento, None, escritor=bronze, entorno=ENTORNO, http=ClienteFalso(ServidorAlpaca(barras, acciones)),
                reloj=reloj, dormir=sin_dormir)
    precios = {"SPY": [fila_tiingo(d, 600.0 + i, div=2.0 if d == "2025-07-02" else 0.0) for i, d in enumerate(SESIONES)],
               "NVDA": [fila_tiingo(d, 150.0 if d < "2025-07-07" else 15.0, split=10.0 if d == "2025-07-07" else 1.0)
                        for d in SESIONES]}
    ht.ejecutar({**evento, "datasets": None}, None, escritor=bronze, entorno=ENTORNO,
                http=ClienteFalso(ServidorTiingo(precios)), reloj=reloj, dormir=sin_dormir)


def leer(almacen, tabla, fuente, anio):
    return pq.read_table(io.BytesIO(almacen.leer(llave_particion(tabla, fuente, anio))))


def test_silver_tipado_calendario_split_dividendo(bronze, tmp_path, calendario):
    reloj = RelojFalso(dt.datetime(2025, 7, 9, 1, 0, tzinfo=dt.timezone.utc))
    cargar_bronze(bronze, reloj)
    almacen = AlmacenLocal(tmp_path / "silver")
    r = transformar(bronze, almacen, calendario, reloj=reloj)
    assert not r["errores"] and r["rechazos"] == {"alpaca:sin_sesion_xnys": 1}
    assert r["muestras_rechazo"][0]["fecha"] == "2025-07-04"
    tb = leer(almacen, "barras_diarias", "alpaca", 2025)
    assert tb.schema.equals(ESQUEMA_BARRAS)
    df = tb.to_pandas()
    assert len(df) == 10 and dt.date(2025, 7, 4) not in set(df["fecha"])
    # Crudo SIN ajuste: el cierre de NVDA cae 10x el día del split.
    nv = df[df.ticker == "NVDA"].set_index("fecha")["cierre"]
    assert nv[dt.date(2025, 7, 3)] == 150.0 and nv[dt.date(2025, 7, 7)] == 15.0
    assert df["sha256_origen"].str.len().eq(64).all() and df["archivo_origen"].str.startswith("bronze/alpaca/").all()
    ta = leer(almacen, "acciones_corporativas", "alpaca", 2025)
    assert ta.schema.equals(ESQUEMA_ACCIONES)
    ac = ta.to_pandas().set_index(["ticker", "tipo"])
    assert ac.loc[("NVDA", "split"), "factor_split"] == 10.0
    assert ac.loc[("SPY", "dividendo"), "dividendo"] == pytest.approx(2.0)  # regular + especial el mismo día
    assert ac["fecha_ex_es_sesion"].all()
    at = leer(almacen, "acciones_corporativas", "tiingo", 2025).to_pandas().set_index(["ticker", "tipo"])
    assert at.loc[("NVDA", "split"), "factor_split"] == 10.0 and at.loc[("SPY", "dividendo"), "dividendo"] == 2.0
    assert len(leer(almacen, "barras_diarias", "tiingo", 2025)) == 10


def test_idempotente_e_incremental_con_correccion(bronze, tmp_path, calendario):
    reloj = RelojFalso(dt.datetime(2025, 7, 9, 1, 0, tzinfo=dt.timezone.utc))
    cargar_bronze(bronze, reloj)
    almacen = AlmacenLocal(tmp_path / "silver")
    transformar(bronze, almacen, calendario, reloj=reloj)
    antes = leer(almacen, "barras_diarias", "alpaca", 2025)
    transformar(bronze, almacen, calendario, reloj=reloj)  # sin bronze nuevo: mismo resultado
    assert leer(almacen, "barras_diarias", "alpaca", 2025).drop(["ingested_at"]).equals(antes.drop(["ingested_at"]))
    # Al día siguiente el proveedor corrige NVDA: gana la observación más reciente.
    reloj.avanzar(days=1)
    cargar_bronze(bronze, reloj, cierre_nvda=151.0)
    transformar(bronze, almacen, calendario, reloj=reloj)
    df = leer(almacen, "barras_diarias", "alpaca", 2025).to_pandas()
    assert len(df) == 10
    assert df[(df.ticker == "NVDA") & (df.fecha == dt.date(2025, 7, 1))]["cierre"].item() == 151.0


def test_crudo_alterado_no_entra_y_alarma(bronze, tmp_path, calendario):
    reloj = RelojFalso(dt.datetime(2025, 7, 9, 1, 0, tzinfo=dt.timezone.utc))
    cargar_bronze(bronze, reloj)
    import gzip

    llave = next(k for k in bronze.listar("bronze/tiingo/precios_diarios/") if k.endswith(".json.gz"))
    ruta = bronze._ruta(llave)
    ruta.write_bytes(gzip.compress(b"[]"))  # alguien "arregla" el crudo a mano
    with pytest.raises(hs.FallaSilver, match="sha256"):
        hs.ejecutar({}, None, bronze=bronze, almacen=AlmacenLocal(tmp_path / "silver"), calendario=calendario,
                    reloj=reloj)
    # Lo demás sí entró y quedó el reporte de calidad.
    s = AlmacenLocal(tmp_path / "silver")
    assert s.leer(llave_particion("barras_diarias", "alpaca", 2025)) is not None
    assert s.listar("silver/_calidad/")


def test_fuentes_leen_bronze_y_alimentan_el_panel(bronze, calendario):
    reloj = RelojFalso(dt.datetime(2025, 7, 9, 1, 0, tzinfo=dt.timezone.utc))
    cargar_bronze(bronze, reloj)
    for fuente in (FuenteAlpaca(bronze=bronze), FuenteTiingo(bronze=bronze)):
        b = fuente.barras_crudas(["SPY", "NVDA"], "2025-07-01", "2025-07-08")
        a = fuente.acciones_corporativas(["SPY", "NVDA"], "2025-07-01", "2025-07-08")
        if fuente.nombre == "alpaca":
            b = b[b.fecha != pd.Timestamp("2025-07-04")]  # el feriado lo filtra silver; aquí se lee el crudo
        assert list(a.columns) == ["fecha", "simbolo", "split", "dividendo"] and len(a) == 2
        p = Panel.desde_largo(b, a)
        aj = p.ajustado("cierre")["NVDA"]
        assert aj[pd.Timestamp("2025-07-07")] / aj[pd.Timestamp("2025-07-03")] == pytest.approx(1.0)


def test_parquet_sin_zstd_cae_a_snappy(monkeypatch):
    """La capa de pyarrow de la Lambda no trae zstd: el transformador no debe tronar por eso."""
    import pyarrow as pa
    from eslabon.silver import transformar as tr

    assert tr.COMPRESION in ("zstd", "snappy")
    monkeypatch.setattr(tr, "COMPRESION", "snappy")
    fila = {"ticker": "SPY", "fecha": dt.date(2025, 1, 2), "apertura": 1.0, "maximo": 2.0, "minimo": 0.5,
            "cierre": 1.5, "volumen": 10, "num_operaciones": 3, "vwap": 1.2,
            "ingested_at": dt.datetime(2025, 1, 3, tzinfo=dt.timezone.utc), "sha256_origen": "x",
            "archivo_origen": "y"}
    datos = tr.a_parquet([fila], ESQUEMA_BARRAS)
    assert pq.ParquetFile(io.BytesIO(datos)).metadata.row_group(0).column(0).compression == "SNAPPY"
    assert tr.de_parquet(datos)[0]["ticker"] == "SPY"
    assert pa.Codec.is_available("snappy")


def test_pre2016_tiingo_es_fuente_unica_en_el_reporte(bronze, tmp_path, calendario):
    """Carga histórica antes de 2016 (solo Tiingo): silver la acepta y el reporte la marca como fuente única."""
    reloj = RelojFalso(dt.datetime(2026, 10, 24, 1, 0, tzinfo=dt.timezone.utc))
    d2015 = ["2015-12-28", "2015-12-29", "2015-12-30", "2015-12-31"]
    d2016 = ["2016-01-04", "2016-01-05"]
    precios = {"SPY": [fila_tiingo(d, 200.0 + i) for i, d in enumerate(d2015 + d2016)],
               "NVDA": [fila_tiingo(d, 30.0) for d in d2015 + d2016]}
    entorno = {**ENTORNO, "ESLABON_UNIVERSO": uni.compacto(uni.Universo("t1", "2016-01-01", ("SPY", "NVDA"), ()))}
    r = ht.ejecutar({"modo": "historico", "desde": "2000-01-01", "hasta": "2016-01-05"}, None, escritor=bronze,
                    entorno=entorno, http=ClienteFalso(ServidorTiingo(precios)), reloj=reloj, dormir=sin_dormir)
    assert r["completo"] and r["trabajo"] == "historico-2000-01-01-t1-2016-01-05"
    barras = {"SPY": [barra_alpaca(d, 200.0, hora_utc="05:00:00") for d in d2016]}  # Alpaca: solo 2016 y sin NVDA
    ha.ejecutar({"modo": "historico", "desde": "2016-01-04", "hasta": "2016-01-05", "datasets": ["barras_1d"]}, None,
                escritor=bronze, entorno=entorno, http=ClienteFalso(ServidorAlpaca(barras)), reloj=reloj,
                dormir=sin_dormir)
    almacen = AlmacenLocal(tmp_path / "silver")
    res = transformar(bronze, almacen, calendario, reloj=reloj)
    assert not res["errores"] and not res["rechazos"]
    assert len(leer(almacen, "barras_diarias", "tiingo", 2015)) == 8  # 4 sesiones x 2 tickers
    cob = res["cobertura_fuentes"]
    assert cob["anios"] == {"2015": ["tiingo"], "2016": ["alpaca", "tiingo"]}
    assert cob["periodos_fuente_unica"] == [{"anio": 2015, "fuente": "tiingo",
                                             "motivo": "antes de que exista Alpaca (2016)"}]
    assert cob["tickers_fuente_unica"] == {"2016": {"tiingo": ["NVDA"]}}
    # El reporte de calidad guardado lleva la marca.
    import json as _json
    rep = _json.loads(almacen.leer(almacen.listar("silver/_calidad/")[-1]))
    assert rep["cobertura_fuentes"]["anios_fuente_unica"] == 1


def test_calendario_xnys_feriados(calendario):
    s = calendario.sesiones(dt.date(2024, 12, 23), dt.date(2025, 1, 10))
    assert dt.date(2024, 12, 25) not in s and dt.date(2025, 1, 1) not in s
    assert dt.date(2025, 1, 9) not in s  # cierre por el funeral de Carter
    assert dt.date(2024, 12, 24) in s and dt.date(2025, 1, 10) in s
