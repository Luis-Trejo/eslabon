"""Spike de S3 Tables (Iceberg administrado): escritura, time travel y conteo de objetos/costo.

Requisitos (solo cuando se haga el spike, NO en la suite de pruebas):
1. `terraform -chdir=infra/lab apply` de un plan con `-var "habilitar_spike_s3tables=true"` (OK de Kike).
2. `C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -m pip install "pyiceberg[pyarrow]>=0.10"` (en el .venv).
3. Correr (perfil `default` = cuenta 881953411486; el script lo verifica y se niega con otra cuenta):

    $env:AWS_PROFILE = "default"
    .venv\\Scripts\\python.exe -I scripts\\spike\\s3tables_prueba.py --confirmar `
        --table-bucket-arn (terraform -chdir=infra/lab output -raw spike_s3tables_bucket_arn)
    # opcional: --parquet ruta\\a\\silver\\datos.parquet  (si no, datos sintéticos con el esquema de silver)
    # al terminar: --borrar-tabla para dejar el table bucket vacío antes de apagar el spike

Qué hace: crea `eslabon_spike.barras_diarias` (esquema de `eslabon.silver.transformar.ESQUEMA_BARRAS` + `fuente`),
escribe en 3 commits (lote 1, lote 2 y una "corrección" con overwrite filtrado), lee el snapshot 1 (time travel) y
verifica que regresa exactamente el lote 1, y mide archivos de datos, manifiestos, metadatos, bytes y el costo
mensual estimado con los precios de docs/investigacion/13. El reporte queda en `data/spike/` (no va a git).

Criterio de decisión (ver infra/README.md, "Spike de S3 Tables"): Iceberg/S3 Tables si (a) time travel funciona
desde pyiceberg y DuckDB/Athena, (b) el costo de objetos monitoreados + compactación a 3 años queda < 2 USD/mes y
(c) escribir desde Lambda no exige más de lo que cabe (pyiceberg + pyarrow < 250 MB o imagen). Si no: Parquet +
manifiesto propio (lo que hay hoy) con snapshots por versión de objeto S3.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

CUENTA = "881953411486"
REGION = "us-east-1"
NAMESPACE = "eslabon_spike"
TABLA = "barras_diarias"
# Precios S3 Tables us-east-1 (docs/investigacion/13; verificar vigencia antes de decidir)
USD_GB_MES = 0.0265
USD_1000_OBJETOS_MONITOREADOS = 0.025
USD_1000_OBJETOS_COMPACTADOS = 0.004
USD_GB_COMPACTADO = 0.05


def verificar_cuenta() -> None:
    import boto3

    cuenta = boto3.Session(profile_name="default").client("sts").get_caller_identity()["Account"]
    if cuenta != CUENTA:
        raise SystemExit(f"cuenta equivocada ({cuenta}); solo {CUENTA} con el perfil default")


def datos_sinteticos(n_tickers: int = 20, desde: str = "2016-01-01", hasta: str = "2026-10-21"):
    import pyarrow as pa

    from eslabon.silver.calendario import CalendarioXNYS
    from eslabon.silver.transformar import ESQUEMA_BARRAS

    sesiones = sorted(CalendarioXNYS("2015-01-01").sesiones(dt.date.fromisoformat(desde), dt.date.fromisoformat(hasta)))
    ahora = dt.datetime(2026, 10, 22, tzinfo=dt.timezone.utc)
    filas = []
    for i in range(n_tickers):
        precio = 50.0 + i
        for k, d in enumerate(sesiones):
            precio *= 1 + ((k * 7 + i * 13) % 11 - 5) / 1000
            filas.append({"ticker": f"SINT{i:02d}", "fecha": d, "apertura": precio, "maximo": precio * 1.01,
                          "minimo": precio * 0.99, "cierre": precio, "volumen": 1_000_000 + k, "num_operaciones": 100,
                          "vwap": precio, "ingested_at": ahora, "sha256_origen": "0" * 64, "archivo_origen": "sintetico"})
    t = pa.Table.from_pylist(filas, schema=ESQUEMA_BARRAS)
    return t.append_column("fuente", pa.array(["sintetica"] * len(t)))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--table-bucket-arn", required=True)
    ap.add_argument("--parquet", help="Parquet de silver a usar en vez de datos sintéticos")
    ap.add_argument("--confirmar", action="store_true", help="sin esto no se toca AWS")
    ap.add_argument("--borrar-tabla", action="store_true", help="borra la tabla del spike y sale")
    args = ap.parse_args()
    if f":{CUENTA}:" not in args.table_bucket_arn:
        raise SystemExit("el table bucket no es de la cuenta 881953411486")
    if not args.confirmar:
        print("modo seco: agrega --confirmar para crear la tabla y escribir (cuesta centavos)")
        return 0
    verificar_cuenta()

    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    from pyiceberg.catalog import load_catalog

    catalogo = load_catalog("s3tables", **{
        "type": "rest",
        "uri": f"https://s3tables.{REGION}.amazonaws.com/iceberg",
        "warehouse": args.table_bucket_arn,
        "rest.sigv4-enabled": "true",
        "rest.signing-name": "s3tables",
        "rest.signing-region": REGION,
    })
    ident = (NAMESPACE, TABLA)
    if args.borrar_tabla:
        catalogo.purge_table(ident) if hasattr(catalogo, "purge_table") else catalogo.drop_table(ident)
        print("tabla borrada")
        return 0

    datos = pq.read_table(args.parquet) if args.parquet else datos_sinteticos()
    if "fuente" not in datos.column_names:
        datos = datos.append_column("fuente", pa.array(["silver"] * len(datos)))
    # Iceberg v2 no tiene timestamp con zona en ms: se pasa a us.
    datos = datos.set_column(datos.schema.get_field_index("ingested_at"), "ingested_at",
                             pc.cast(datos["ingested_at"], pa.timestamp("us", tz="UTC")))
    corte = dt.date(2021, 1, 1)
    lote1 = datos.filter(pc.less(datos["fecha"], pa.scalar(corte)))
    lote2 = datos.filter(pc.greater_equal(datos["fecha"], pa.scalar(corte)))

    t0 = time.time()
    if catalogo.table_exists(ident):
        catalogo.drop_table(ident)
    tabla = catalogo.create_table(ident, schema=datos.schema)
    tabla.append(lote1)
    s1 = tabla.current_snapshot().snapshot_id
    tabla.append(lote2)
    s2 = tabla.current_snapshot().snapshot_id
    # "Corrección del proveedor": reescribe un ticker en 2024 (overwrite con filtro).
    from pyiceberg.expressions import And, EqualTo, GreaterThanOrEqual, LessThan

    filtro = And(EqualTo("ticker", datos["ticker"][0].as_py()),
                 And(GreaterThanOrEqual("fecha", "2024-01-01"), LessThan("fecha", "2025-01-01")))
    parche = datos.filter(pc.and_(pc.equal(datos["ticker"], datos["ticker"][0]),
                                  pc.and_(pc.greater_equal(datos["fecha"], pa.scalar(dt.date(2024, 1, 1))),
                                          pc.less(datos["fecha"], pa.scalar(dt.date(2025, 1, 1))))))
    parche = parche.set_column(parche.schema.get_field_index("cierre"), "cierre", pc.multiply(parche["cierre"], 1.001))
    tabla.overwrite(parche, overwrite_filter=filtro)
    s3 = tabla.current_snapshot().snapshot_id
    t_escritura = time.time() - t0

    t0 = time.time()
    viaje = tabla.scan(snapshot_id=s1).to_arrow()
    actual = tabla.scan().to_arrow()
    t_lectura = time.time() - t0
    ok_viaje = viaje.num_rows == lote1.num_rows
    ok_actual = actual.num_rows == datos.num_rows

    archivos = tabla.inspect.files()
    bytes_datos = sum(archivos["file_size_in_bytes"].to_pylist())
    manifiestos = tabla.inspect.manifests().num_rows
    n_metadata = len(tabla.metadata.metadata_log) + 1
    objetos = archivos.num_rows + manifiestos + n_metadata + len(tabla.metadata.snapshots)  # + manifest lists
    gb = bytes_datos / 1e9
    reporte = {
        "fecha": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "filas": datos.num_rows, "snapshots": [s1, s2, s3],
        "time_travel_ok": ok_viaje, "lectura_actual_ok": ok_actual,
        "archivos_datos": archivos.num_rows, "manifiestos": manifiestos, "metadata_json": n_metadata,
        "objetos_aprox": objetos, "bytes_datos": bytes_datos,
        "segundos_escritura": round(t_escritura, 1), "segundos_lectura": round(t_lectura, 1),
        "usd_mes_estimado": round(gb * USD_GB_MES + objetos / 1000 * USD_1000_OBJETOS_MONITOREADOS, 6),
        "usd_compactacion_estimada": round(objetos / 1000 * USD_1000_OBJETOS_COMPACTADOS + gb * USD_GB_COMPACTADO, 6),
        "nota": "Objetos aproximados desde los metadatos de Iceberg; S3 Tables cobra por objetos monitoreados reales.",
    }
    salida = RAIZ / "data" / "spike" / f"s3tables-{dt.datetime.now():%Y%m%dT%H%M%S}.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(reporte, indent=1), encoding="utf-8")
    print(json.dumps(reporte, indent=1))
    return 0 if ok_viaje and ok_actual else 1


if __name__ == "__main__":
    raise SystemExit(main())
